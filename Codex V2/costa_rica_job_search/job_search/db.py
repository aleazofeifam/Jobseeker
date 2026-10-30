from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from sqlalchemy import DateTime, Float, Integer, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from .dedupe import stable_job_key
from .models import JobPosting, JobStatus, RunSummary


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class RunRecord(Base):
    __tablename__ = "runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    summary_json: Mapped[str | None] = mapped_column(Text)


class JobRecord(Base):
    __tablename__ = "jobs"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    source: Mapped[str] = mapped_column(String(200), index=True)
    source_type: Mapped[str] = mapped_column(String(30), index=True)
    employer_name: Mapped[str | None] = mapped_column(String(300), index=True)
    title: Mapped[str] = mapped_column(String(500), index=True)
    normalized_title: Mapped[str | None] = mapped_column(String(500), index=True)
    location_text: Mapped[str | None] = mapped_column(String(500), index=True)
    workplace_type: Mapped[str] = mapped_column(String(30), index=True)
    costa_rica_eligible: Mapped[str] = mapped_column(String(20), index=True)
    status: Mapped[str] = mapped_column(String(20), index=True)
    match_score: Mapped[float] = mapped_column(Float, default=0, index=True)
    canonical_url: Mapped[str | None] = mapped_column(Text)
    source_job_id: Mapped[str | None] = mapped_column(String(300), index=True)
    first_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_run_id: Mapped[str] = mapped_column(String(36), index=True)
    last_run_id: Mapped[str] = mapped_column(String(36), index=True)
    consecutive_misses: Mapped[int] = mapped_column(Integer, default=0)
    alert_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class Database:
    def __init__(self, path: str) -> None:
        db_path = Path(path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine(f"sqlite:///{db_path}", future=True)
        Base.metadata.create_all(self.engine)

    def start_run(self) -> RunSummary:
        run_id = str(uuid.uuid4())
        started = utcnow()
        with Session(self.engine) as session:
            session.add(RunRecord(id=run_id, started_at=started))
            session.commit()
        return RunSummary(run_id=run_id, started_at=started)

    def finish_run(self, summary: RunSummary) -> None:
        summary.finished_at = summary.finished_at or utcnow()
        with Session(self.engine) as session:
            record = session.get(RunRecord, summary.run_id)
            if record:
                record.finished_at = summary.finished_at
                record.summary_json = summary.model_dump_json()
            session.commit()

    def upsert_jobs(self, run_id: str, jobs: Iterable[JobPosting]) -> list[str]:
        new_keys: list[str] = []
        now = utcnow()
        with Session(self.engine) as session:
            for job in jobs:
                key = stable_job_key(job)
                record = session.get(JobRecord, key)
                if record is None:
                    new_keys.append(key)
                    record = JobRecord(
                        key=key,
                        source=job.source,
                        source_type=job.source_type.value,
                        employer_name=job.employer_name,
                        title=job.title,
                        normalized_title=job.normalized_title,
                        location_text=job.location_text,
                        workplace_type=job.workplace_type.value,
                        costa_rica_eligible=job.costa_rica_eligible.value,
                        status=job.status.value,
                        match_score=job.match_score,
                        canonical_url=job.canonical_url,
                        source_job_id=job.source_job_id,
                        first_seen=job.first_seen,
                        last_seen=now,
                        created_run_id=run_id,
                        last_run_id=run_id,
                        consecutive_misses=0,
                        payload_json=job.model_dump_json(exclude={"raw"}),
                        updated_at=now,
                    )
                    session.add(record)
                else:
                    job.first_seen = record.first_seen.replace(tzinfo=timezone.utc) if record.first_seen.tzinfo is None else record.first_seen
                    job.last_seen = now
                    record.source = job.source
                    record.source_type = job.source_type.value
                    record.employer_name = job.employer_name
                    record.title = job.title
                    record.normalized_title = job.normalized_title
                    record.location_text = job.location_text
                    record.workplace_type = job.workplace_type.value
                    record.costa_rica_eligible = job.costa_rica_eligible.value
                    record.status = job.status.value
                    record.match_score = job.match_score
                    record.canonical_url = job.canonical_url
                    record.source_job_id = job.source_job_id
                    record.last_seen = now
                    record.last_run_id = run_id
                    record.consecutive_misses = 0
                    record.payload_json = job.model_dump_json(exclude={"raw"})
                    record.updated_at = now
            session.commit()
        return new_keys

    def mark_missing(self, run_id: str, successful_sources: Iterable[str], threshold: int) -> list[str]:
        source_set = set(successful_sources)
        expired: list[str] = []
        if not source_set:
            return expired
        now = utcnow()
        with Session(self.engine) as session:
            records = session.scalars(select(JobRecord).where(JobRecord.source.in_(source_set), JobRecord.last_run_id != run_id)).all()
            for record in records:
                record.consecutive_misses += 1
                record.updated_at = now
                if record.consecutive_misses >= threshold and record.status != JobStatus.EXPIRED.value:
                    record.status = JobStatus.EXPIRED.value
                    payload = json.loads(record.payload_json)
                    payload["status"] = JobStatus.EXPIRED.value
                    payload["verification_status"] = "missing_two_runs"
                    payload["rejection_reason"] = "La vacante desapareció en ejecuciones consecutivas"
                    record.payload_json = json.dumps(payload, ensure_ascii=False, default=str)
                    expired.append(record.key)
            session.commit()
        return expired

    def load_jobs(self, *, include_expired: bool = True) -> list[JobPosting]:
        with Session(self.engine) as session:
            statement = select(JobRecord)
            if not include_expired:
                statement = statement.where(JobRecord.status != JobStatus.EXPIRED.value)
            records = session.scalars(statement.order_by(JobRecord.match_score.desc())).all()
            jobs: list[JobPosting] = []
            for record in records:
                try:
                    jobs.append(JobPosting.model_validate_json(record.payload_json))
                except Exception:
                    continue
            return jobs

    def load_jobs_by_keys(self, keys: Iterable[str]) -> list[JobPosting]:
        key_list = list(keys)
        if not key_list:
            return []
        with Session(self.engine) as session:
            records = session.scalars(select(JobRecord).where(JobRecord.key.in_(key_list))).all()
            return [JobPosting.model_validate_json(record.payload_json) for record in records]

    def jobs_seen_in_run(self, run_id: str) -> list[JobPosting]:
        with Session(self.engine) as session:
            records = session.scalars(select(JobRecord).where(JobRecord.last_run_id == run_id)).all()
            return [JobPosting.model_validate_json(record.payload_json) for record in records]


    def new_jobs_in_run(self, run_id: str) -> list[JobPosting]:
        with Session(self.engine) as session:
            records = session.scalars(select(JobRecord).where(JobRecord.created_run_id == run_id)).all()
            return [JobPosting.model_validate_json(record.payload_json) for record in records]

    def expired_in_run(self, run_id: str) -> list[JobPosting]:
        run = None
        with Session(self.engine) as session:
            run = session.get(RunRecord, run_id)
            if not run:
                return []
            records = session.scalars(
                select(JobRecord).where(
                    JobRecord.status == JobStatus.EXPIRED.value,
                    JobRecord.updated_at >= run.started_at,
                )
            ).all()
            return [JobPosting.model_validate_json(record.payload_json) for record in records]


    def latest_run_id(self) -> str | None:
        with Session(self.engine) as session:
            record = session.scalars(select(RunRecord).order_by(RunRecord.started_at.desc()).limit(1)).first()
            return record.id if record else None

    def mark_alerted(self, keys: Iterable[str]) -> None:
        key_list = list(keys)
        if not key_list:
            return
        with Session(self.engine) as session:
            records = session.scalars(select(JobRecord).where(JobRecord.key.in_(key_list))).all()
            now = utcnow()
            for record in records:
                record.alert_sent_at = now
            session.commit()
