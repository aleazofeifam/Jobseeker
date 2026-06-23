import uuid
from datetime import datetime, timezone

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.config import get_settings
from app.connectors.registry import get_connectors
from app.connectors.types import ConnectorSearchInput
from app.db.models import (
    CompanyMemory,
    Job,
    Search,
    SearchResult,
    SearchSourceRun,
)
from app.embeddings.provider import embed_texts
from app.pipeline.dedupe.pipeline import dedupe_jobs
from app.pipeline.normalizer import normalize_raw_job
from app.pipeline.personalization.rank_adjustments import apply_personalization
from app.pipeline.query_expansion import expand_query, keyword_tokens, matches_any_keyword, primary_term
from app.pipeline.ingestion.ats_crawler import upsert_job
from app.pipeline.scoring.final_score import rank_jobs
from app.pipeline.crm.duplicate_apply_check import reconcile_pipeline_after_dedup
from app.pipeline.crm.signal_derivation import derive_signals_for_companies
from app.utils.enums import ConnectorId, SearchStatus, SourceRunStatus
from app.utils.fingerprint import normalize_text
from app.db.models import ApplicationPipelineItem


def search_index(db: Session, query: str, filters: dict) -> list[Job]:
    tokens = keyword_tokens(query)
    q = db.query(Job).filter(Job.is_stale.is_(False))
    if filters.get("country_code"):
        q = q.filter(Job.country_code == filters["country_code"])
    if filters.get("remote_type"):
        q = q.filter(or_(Job.remote_type == filters["remote_type"], Job.remote_type == "unknown"))
    if filters.get("eligibility_flag"):
        q = q.filter(Job.eligibility_flag == filters["eligibility_flag"])
    jobs = q.limit(150).all()
    if not tokens:
        return jobs
    return [j for j in jobs if matches_any_keyword(f"{j.title} {j.description_clean}", tokens)]


def execute_search(db: Session, search_id: uuid.UUID) -> None:
    search = db.get(Search, search_id)
    if not search:
        return
    search.status = SearchStatus.PARTIAL
    db.commit()

    filters = search.filters or {}
    expanded = expand_query(search.query_text)
    search.expanded_keywords = expanded
    db.commit()

    normalized_jobs = []
    for job in search_index(db, search.query_text, filters):
        from app.connectors.types import NormalizedJobData

        normalized_jobs.append(
            NormalizedJobData(
                canonical_fingerprint=job.canonical_fingerprint,
                title=job.title,
                normalized_title=job.normalized_title,
                company=job.company,
                normalized_company=job.normalized_company,
                location_raw=job.location_raw,
                city=job.city,
                region=job.region,
                country=job.country,
                country_code=job.country_code,
                remote_type=job.remote_type,
                remote_scope=job.remote_scope,
                employment_type=job.employment_type,
                seniority=job.seniority,
                salary_min=job.salary_min,
                salary_max=job.salary_max,
                salary_currency=job.salary_currency,
                salary_period=job.salary_period,
                posted_at=job.posted_at,
                source=job.source,
                source_job_id=job.source_job_id,
                source_url=job.source_url,
                apply_url=job.apply_url,
                description=job.description,
                description_clean=job.description_clean,
                description_summary=job.description_summary,
                visa_sponsorship=job.visa_sponsorship,
                relocation_support=job.relocation_support,
                eligibility_flag=job.eligibility_flag,
                easy_apply=job.easy_apply,
                field_provenance=job.field_provenance or {},
                source_confidence_score=job.source_confidence_score,
            )
        )

    connectors = get_connectors()
    live_sources = [ConnectorId.REMOTIVE, ConnectorId.ARBEITNOW]
    settings = get_settings()
    if settings.enable_jobspy:
        live_sources.append(ConnectorId.JOBSPY)
    if settings.enable_usajobs:
        live_sources.append(ConnectorId.USAJOBS)

    primary = primary_term(search.query_text)
    tokens = keyword_tokens(search.query_text)
    for source_id in live_sources:
        connector = connectors.get(source_id)
        if not connector:
            continue
        run = SearchSourceRun(search_id=search.id, source=source_id, status=SourceRunStatus.RUNNING)
        db.add(run)
        db.commit()
        result = connector.search(
            ConnectorSearchInput(
                keywords=primary,
                include_keywords=tokens,
                location=filters.get("location"),
                limit=50,
            )
        )
        run.status = result.status
        run.job_count = len(result.jobs)
        run.duration_ms = result.duration_ms
        run.error_message = (result.error or {}).get("message") if result.error else None
        for raw in result.jobs:
            normalized_jobs.append(normalize_raw_job(raw))
        db.commit()

    deduped = dedupe_jobs(normalized_jobs)
    # Cap before embedding — CPU in Docker cannot encode hundreds of jobs in one search.
    MAX_EMBED = 75
    if len(deduped) > MAX_EMBED:
        deduped = deduped[:MAX_EMBED]
    # Batch embeddings once (CPU is slow per-call). Reuse vectors for both semantic
    # scoring and persistence to avoid hundreds of single-job encodes.
    vectors_by_fp: dict[str, list[float]] = {}
    semantic_scores: dict[str, float] = {}
    if deduped:
        query_vec = embed_texts([search.query_text])[0]
        job_texts = [f"{j.title} {j.company}" for j in deduped]
        job_vecs = embed_texts(job_texts)
        for job, vec in zip(deduped, job_vecs):
            vectors_by_fp[job.canonical_fingerprint] = vec
            semantic_scores[job.canonical_fingerprint] = sum(a * b for a, b in zip(query_vec, vec))

    ranked = rank_jobs(deduped, filters, semantic_scores)
    pipeline_items = db.query(ApplicationPipelineItem).all()
    company_memories = db.query(CompanyMemory).all()
    personalized = apply_personalization(
        ranked, pipeline_items, company_memories, enabled=filters.get("personalization", True)
    )

    # Persist only the top results to keep search responsive; embeddings are reused.
    MAX_PERSIST = 75
    personalized = personalized[:MAX_PERSIST]

    db.query(SearchResult).filter(SearchResult.search_id == search.id).delete()
    result_companies: list[str] = []
    for idx, entry in enumerate(personalized):
        job_data = entry["job"]
        db_job = upsert_job(db, job_data, embedding_vector=vectors_by_fp.get(job_data.canonical_fingerprint))
        result_companies.append(db_job.company)
        db.add(
            SearchResult(
                search_id=search.id,
                job_id=db_job.id,
                duplicate_group_id=getattr(job_data, "duplicate_group_id", None),
                final_score=getattr(job_data, "final_score", 0),
                personalized_score=entry["personalized_score"],
                personalization_adjustments=entry["adjustments"],
                rank_position=idx + 1,
            )
        )
    search.status = SearchStatus.COMPLETE
    search.result_count = len(personalized)
    db.commit()

    # Keep pipeline items anchored to canonical jobs, and refresh inferred company
    # signals from the jobs we just indexed.
    fingerprint_map = {j.canonical_fingerprint: j.canonical_fingerprint for j in deduped}
    reconcile_pipeline_after_dedup(db, fingerprint_map)
    derive_signals_for_companies(db, result_companies)
