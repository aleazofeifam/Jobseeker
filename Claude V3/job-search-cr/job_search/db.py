"""Persistencia en SQLite mediante SQLAlchemy 2.0."""
from __future__ import annotations

import logging
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Iterable, Optional

from sqlalchemy import Date, DateTime, Float, Integer, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from job_search.models import JobPosting

log = logging.getLogger(__name__)

MUTABLE_FIELDS = [
    "title", "normalized_title", "department", "seniority", "employment_type",
    "workplace_type", "country", "city", "location_text", "latitude", "longitude",
    "distance_from_tres_rios_km", "estimated_commute_category", "remote_region",
    "costa_rica_eligible", "eligibility_reason", "contractor_or_employee",
    "salary_min", "salary_max", "salary_currency", "compensation_period",
    "commission_or_ote", "description", "requirements", "posted_date", "closing_date",
    "application_url", "canonical_url", "recruiter_name", "recruiter_company",
    "match_score", "location_score", "role_score", "industry_score",
    "seniority_score", "remote_eligibility_score", "freshness_score",
    "rejection_reason", "status", "legal_employer_or_eor",
]


class Base(DeclarativeBase):
    pass


class JobRow(Base):
    __tablename__ = "job_postings"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    source: Mapped[str] = mapped_column(String(120), index=True)
    source_type: Mapped[str] = mapped_column(String(30))
    employer_name: Mapped[str] = mapped_column(String(200), index=True)
    legal_employer_or_eor: Mapped[Optional[str]] = mapped_column(String(200))
    title: Mapped[str] = mapped_column(String(300))
    normalized_title: Mapped[str] = mapped_column(String(300), index=True)
    department: Mapped[Optional[str]] = mapped_column(String(200))
    seniority: Mapped[Optional[str]] = mapped_column(String(50))
    employment_type: Mapped[Optional[str]] = mapped_column(String(80))
    workplace_type: Mapped[str] = mapped_column(String(20))
    country: Mapped[Optional[str]] = mapped_column(String(80), index=True)
    city: Mapped[Optional[str]] = mapped_column(String(120))
    location_text: Mapped[str] = mapped_column(Text, default="")
    latitude: Mapped[Optional[float]] = mapped_column(Float)
    longitude: Mapped[Optional[float]] = mapped_column(Float)
    distance_from_tres_rios_km: Mapped[Optional[float]] = mapped_column(Float)
    estimated_commute_category: Mapped[Optional[str]] = mapped_column(String(30))
    remote_region: Mapped[Optional[str]] = mapped_column(String(60))
    costa_rica_eligible: Mapped[str] = mapped_column(String(10), index=True)
    eligibility_reason: Mapped[str] = mapped_column(Text, default="")
    contractor_or_employee: Mapped[str] = mapped_column(String(20), default="unknown")
    salary_min: Mapped[Optional[float]] = mapped_column(Float)
    salary_max: Mapped[Optional[float]] = mapped_column(Float)
    salary_currency: Mapped[Optional[str]] = mapped_column(String(10))
    compensation_period: Mapped[Optional[str]] = mapped_column(String(20))
    commission_or_ote: Mapped[Optional[str]] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    requirements: Mapped[str] = mapped_column(Text, default="")
    technologies: Mapped[str] = mapped_column(Text, default="")
    language_requirements: Mapped[str] = mapped_column(String(200), default="")
    posted_date: Mapped[Optional[date]] = mapped_column(Date)
    closing_date: Mapped[Optional[date]] = mapped_column(Date)
    first_seen: Mapped[datetime] = mapped_column(DateTime)
    last_seen: Mapped[datetime] = mapped_column(DateTime)
    application_url: Mapped[str] = mapped_column(Text)
    canonical_url: Mapped[str] = mapped_column(Text)
    source_job_id: Mapped[Optional[str]] = mapped_column(String(200))
    recruiter_name: Mapped[Optional[str]] = mapped_column(String(200))
    recruiter_company: Mapped[Optional[str]] = mapped_column(String(200))
    match_score: Mapped[int] = mapped_column(Integer, index=True, default=0)
    location_score: Mapped[int] = mapped_column(Integer, default=0)
    role_score: Mapped[int] = mapped_column(Integer, default=0)
    industry_score: Mapped[int] = mapped_column(Integer, default=0)
    seniority_score: Mapped[int] = mapped_column(Integer, default=0)
    remote_eligibility_score: Mapped[int] = mapped_column(Integer, default=0)
    freshness_score: Mapped[int] = mapped_column(Integer, default=0)
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), index=True, default="active")
    miss_count: Mapped[int] = mapped_column(Integer, default=0)


class RunRow(Base):
    __tablename__ = "runs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    started_at: Mapped[datetime] = mapped_column(DateTime)
    sources: Mapped[str] = mapped_column(Text, default="")
    new_jobs: Mapped[int] = mapped_column(Integer, default=0)
    total_active: Mapped[int] = mapped_column(Integer, default=0)


class GeoCacheRow(Base):
    __tablename__ = "geocode_cache"
    query: Mapped[str] = mapped_column(String(300), primary_key=True)
    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)


class AtsResolutionRow(Base):
    __tablename__ = "ats_resolutions"
    source_name: Mapped[str] = mapped_column(String(120), primary_key=True)
    connector: Mapped[str] = mapped_column(String(50))
    token: Mapped[str] = mapped_column(String(200))


class Database:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine(f"sqlite:///{path}", future=True)
        Base.metadata.create_all(self.engine)

    def session(self) -> Session:
        return Session(self.engine)

    # ── upsert ────────────────────────────────────────────────
    def upsert_job(self, s: Session, job: JobPosting, now: datetime) -> bool:
        """Inserta o actualiza. Devuelve True si es nueva."""
        row = s.get(JobRow, job.id)
        if row is None:
            row = JobRow(
                id=job.id, source=job.source, source_type=str(job.source_type),
                employer_name=job.employer_name, source_job_id=job.source_job_id,
                first_seen=now, last_seen=now, miss_count=0,
            )
            for f in MUTABLE_FIELDS:
                setattr(row, f, getattr(job, f))
            row.technologies = "; ".join(job.technologies)
            row.language_requirements = "; ".join(job.language_requirements)
            s.add(row)
            return True
        # existente: refrescar campos mutables sin tocar first_seen
        previous_status = row.status
        for f in MUTABLE_FIELDS:
            setattr(row, f, getattr(job, f))
        row.technologies = "; ".join(job.technologies)
        row.language_requirements = "; ".join(job.language_requirements)
        if previous_status == "expired" and job.status == "active":
            row.status = "active"  # reapareció
        row.last_seen = now
        row.miss_count = 0
        return False

    def mark_missing(self, s: Session, fetched_sources: Iterable[str],
                     seen_ids: set[str], now: datetime) -> int:
        """Incrementa miss_count para activos no vistos; 2 fallos → expired."""
        expired = 0
        stmt = select(JobRow).where(JobRow.source.in_(list(fetched_sources)),
                                    JobRow.status.in_(["active", "review"]))
        for row in s.scalars(stmt):
            if row.id in seen_ids:
                continue
            row.miss_count += 1
            if row.miss_count >= 2:
                row.status = "expired"
                row.rejection_reason = "Desapareció del portal en 2 ejecuciones consecutivas"
                expired += 1
        return expired

    # ── caché de geocodificación ──────────────────────────────
    def geo_cache_get(self, query: str) -> Optional[tuple[float, float]]:
        with self.session() as s:
            row = s.get(GeoCacheRow, query[:300])
            return (row.lat, row.lon) if row else None

    def geo_cache_set(self, query: str, coords: tuple[float, float]) -> None:
        with self.session() as s:
            s.merge(GeoCacheRow(query=query[:300], lat=coords[0], lon=coords[1]))
            s.commit()

    # ── caché de resolución ATS (conector `auto`) ─────────────
    def ats_get(self, source_name: str) -> Optional[tuple[str, str]]:
        with self.session() as s:
            row = s.get(AtsResolutionRow, source_name)
            return (row.connector, row.token) if row else None

    def ats_set(self, source_name: str, connector: str, token: str) -> None:
        with self.session() as s:
            s.merge(AtsResolutionRow(source_name=source_name, connector=connector, token=token))
            s.commit()
