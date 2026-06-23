import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.connectors.registry import get_connectors
from app.connectors.types import ConnectorSearchInput
from app.db.models import IngestionRun, Job, JobEmbedding, JobSourceRecord, RawJobRecord, TargetCompany
from app.embeddings.provider import embed_texts, job_embedding_text
from app.pipeline.dedupe.pipeline import dedupe_jobs
from app.pipeline.normalizer import normalize_raw_job
from app.utils.fingerprint import normalize_text


def crawl_ats_boards(db: Session, ats_filter: str | None = None, limit_companies: int | None = None) -> IngestionRun:
    run = IngestionRun(source="ats_crawl", status="running")
    db.add(run)
    db.commit()
    db.refresh(run)

    query = db.query(TargetCompany).filter(TargetCompany.active.is_(True), TargetCompany.verified.is_(True))
    if ats_filter:
        query = query.filter(TargetCompany.ats == ats_filter)
    companies = query.all()
    if limit_companies:
        companies = companies[:limit_companies]

    connectors = get_connectors()
    errors = []
    total_jobs = 0

    by_ats: dict[str, list[dict]] = {}
    for company in companies:
        by_ats.setdefault(company.ats, []).append({"slug": company.slug, "name": company.name})

    for ats, slugs in by_ats.items():
        connector = connectors.get(ats)
        if not connector:
            continue
        result = connector.search(ConnectorSearchInput(company_slugs=slugs, limit=5000))
        for raw in result.jobs:
            try:
                db.add(RawJobRecord(ingestion_run_id=run.id, source=raw.source, payload=raw.raw_payload or {}))
                normalized = normalize_raw_job(raw)
                upsert_job(db, normalized)
                total_jobs += 1
            except Exception as exc:  # noqa: BLE001
                db.rollback()
                errors.append(f"{raw.title or raw.source_job_id}: {exc}")
        if result.error:
            errors.append(result.error)
        run.companies_processed += len(slugs)

    run.jobs_ingested = total_jobs
    run.errors = errors or None
    run.status = "complete"
    run.finished_at = datetime.now(timezone.utc)
    db.commit()
    return run


def crawl_company_board(db: Session, company_id: uuid.UUID) -> dict:
    company = db.query(TargetCompany).filter(TargetCompany.id == company_id).first()
    if not company:
        raise ValueError("Company not found")
    if not company.verified:
        raise ValueError("Company is not verified")
    if not company.active:
        raise ValueError("Company is not active")

    connector = get_connectors().get(company.ats)
    if not connector:
        raise ValueError(f"No connector for ATS: {company.ats}")

    run = IngestionRun(source=f"ats_crawl:{company.slug}", status="running")
    db.add(run)
    db.commit()
    db.refresh(run)

    slugs = [{"slug": company.slug, "name": company.name}]
    result = connector.search(ConnectorSearchInput(company_slugs=slugs, limit=5000))
    total_jobs = 0
    job_errors: list[str] = []
    for raw in result.jobs:
        try:
            db.add(RawJobRecord(ingestion_run_id=run.id, source=raw.source, payload=raw.raw_payload or {}))
            normalized = normalize_raw_job(raw)
            upsert_job(db, normalized)
            total_jobs += 1
        except Exception as exc:  # noqa: BLE001 — log and continue per job
            db.rollback()
            job_errors.append(f"{raw.title or raw.source_job_id}: {exc}")

    company.job_count_last_seen = total_jobs
    run.companies_processed = 1
    run.jobs_ingested = total_jobs
    errors = ([result.error] if result.error else []) + job_errors
    run.errors = errors or None
    run.status = "complete"
    run.finished_at = datetime.now(timezone.utc)
    db.commit()

    return {
        "company_id": str(company.id),
        "name": company.name,
        "jobs_ingested": total_jobs,
        "error": result.error,
        "job_errors": job_errors[:5] if job_errors else None,
    }


def upsert_job(db: Session, normalized, embedding_vector: list[float] | None = None) -> Job:  # noqa: ANN001
    existing = db.query(Job).filter(Job.canonical_fingerprint == normalized.canonical_fingerprint).first()
    if existing:
        job = existing
        if len(normalized.description_clean or "") > len(job.description_clean or ""):
            job.description = normalized.description
            job.description_clean = normalized.description_clean
            job.description_summary = normalized.description_summary
        job.is_stale = False
        job.discovered_at = datetime.now(timezone.utc)
    else:
        job = Job(
            id=uuid.uuid4(),
            canonical_fingerprint=normalized.canonical_fingerprint,
            title=normalized.title,
            normalized_title=normalized.normalized_title,
            company=normalized.company,
            normalized_company=normalized.normalized_company,
            location_raw=normalized.location_raw,
            city=normalized.city,
            region=normalized.region,
            country=normalized.country,
            country_code=normalized.country_code,
            remote_type=normalized.remote_type,
            remote_scope=normalized.remote_scope,
            employment_type=normalized.employment_type,
            seniority=normalized.seniority,
            salary_min=normalized.salary_min,
            salary_max=normalized.salary_max,
            salary_currency=normalized.salary_currency,
            salary_period=normalized.salary_period,
            posted_at=normalized.posted_at,
            source=normalized.source,
            source_job_id=normalized.source_job_id,
            source_url=normalized.source_url,
            apply_url=normalized.apply_url,
            description=normalized.description,
            description_clean=normalized.description_clean,
            description_summary=normalized.description_summary,
            visa_sponsorship=normalized.visa_sponsorship,
            relocation_support=normalized.relocation_support,
            eligibility_flag=normalized.eligibility_flag,
            easy_apply=normalized.easy_apply,
            field_provenance=normalized.field_provenance,
            source_confidence_score=normalized.source_confidence_score,
            raw_payload=normalized.raw_payload,
        )
        db.add(job)
        db.flush()

    for rec in normalized.source_records:
        exists = (
            db.query(JobSourceRecord)
            .filter(
                JobSourceRecord.job_id == job.id,
                JobSourceRecord.source == rec["source"],
                JobSourceRecord.source_job_id == rec.get("source_job_id"),
            )
            .first()
        )
        if not exists:
            db.add(
                JobSourceRecord(
                    job_id=job.id,
                    source=rec["source"],
                    source_job_id=rec.get("source_job_id"),
                    source_url=rec.get("source_url"),
                    apply_url=rec.get("apply_url"),
                )
            )

    if not job.embedding:
        from app.config import get_settings

        settings = get_settings()
        try:
            vector = embedding_vector if embedding_vector is not None else embed_texts([job_embedding_text(job)])[0]
            db.add(JobEmbedding(job_id=job.id, model=settings.embedding_model, vector=vector))
        except Exception:
            pass  # job stays indexed; semantic search falls back to keyword match
    db.commit()
    return job
