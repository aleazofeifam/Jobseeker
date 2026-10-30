from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone

from .alerts import send_alerts
from .config import AppConfig, SourceConfig
from .db import Database
from .dedupe import deduplicate_jobs
from .eligibility import classify_eligibility
from .exporting import export_jobs
from .http import AsyncHttpClient
from .location import Geocoder
from .models import JobPosting, JobStatus, RunSummary, WorkplaceType
from .normalization import normalize_job
from .reporting import generate_report
from .scoring import score_job
from .sources import SourceContext, build_source
from .verification import verify_jobs

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class PipelineResult:
    summary: RunSummary
    jobs: list[JobPosting] = field(default_factory=list)
    view_jobs: list[JobPosting] = field(default_factory=list)
    new_jobs: list[JobPosting] = field(default_factory=list)
    expired_jobs: list[JobPosting] = field(default_factory=list)
    output_files: dict[str, str] = field(default_factory=dict)


def select_sources(config: AppConfig, source_filter: str | None) -> list[SourceConfig]:
    sources = [source for source in config.search.sources if source.enabled]
    if not source_filter:
        return sources
    needle = source_filter.casefold()
    return [
        source for source in sources
        if needle in source.name.casefold() or needle in (source.employer_name or "").casefold()
    ]


def apply_view_filter(jobs: list[JobPosting], remote_only: bool, near_tres_rios: bool) -> list[JobPosting]:
    result = jobs
    if remote_only:
        result = [job for job in result if job.workplace_type == WorkplaceType.REMOTE]
    if near_tres_rios:
        result = [job for job in result if job.estimated_commute_category in {"Muy cerca", "Cerca"}]
    return result


async def _fetch_one(
    source_config: SourceConfig,
    config: AppConfig,
    http: AsyncHttpClient,
    max_pages: int,
    semaphore: asyncio.Semaphore,
) -> tuple[str, list[JobPosting], str | None]:
    async with semaphore:
        try:
            adapter = await build_source(SourceContext(source=source_config, app_config=config, http=http))
            jobs = await adapter.fetch(max_pages=source_config.max_pages or max_pages)
            logger.info("source_completed", extra={"source": source_config.name, "jobs": len(jobs), "ats": adapter.source.ats})
            return source_config.name, jobs, None
        except Exception as exc:
            logger.error("source_failed", extra={"source": source_config.name, "error": str(exc)})
            return source_config.name, [], str(exc)


def _process_jobs(jobs: list[JobPosting], config: AppConfig, geocoder: Geocoder) -> list[JobPosting]:
    processed: list[JobPosting] = []
    for job in jobs:
        try:
            normalize_job(job, config.search.technology_keywords)
            classify_eligibility(job, config)
            geocoder.enrich(job)
            score_job(job, config)
            if job.role_score < 7.5 and job.status != JobStatus.EXPIRED:
                job.status = JobStatus.REJECTED
                job.rejection_reason = job.rejection_reason or "Baja coincidencia con ventas enterprise, liderazgo comercial o customer success"
            processed.append(job)
        except Exception as exc:
            logger.error("job_normalization_failed", extra={"source": job.source, "title": job.title, "error": str(exc)})
    return processed


async def run_pipeline(
    config: AppConfig,
    *,
    source_filter: str | None = None,
    remote_only: bool = False,
    near_tres_rios: bool = False,
    dry_run: bool = False,
    max_pages: int = 3,
) -> PipelineResult:
    sources = select_sources(config, source_filter)
    now = datetime.now(timezone.utc)
    database = None if dry_run else Database(config.paths.database)
    summary = database.start_run() if database else RunSummary(run_id="dry-run", started_at=now)
    summary.sources_attempted = len(sources)

    if not sources:
        summary.errors.append(f"No source matched filter: {source_filter}")
        summary.finished_at = datetime.now(timezone.utc)
        return PipelineResult(summary=summary)

    geocoder = Geocoder(config)
    async with AsyncHttpClient(config) as http:
        semaphore = asyncio.Semaphore(config.http.concurrency)
        results = await asyncio.gather(
            *(_fetch_one(source, config, http, max_pages, semaphore) for source in sources)
        )
        successful_sources: list[str] = []
        fetched: list[JobPosting] = []
        for source_name, jobs, error in results:
            if error:
                summary.sources_failed += 1
                summary.errors.append(f"{source_name}: {error}")
            else:
                summary.sources_succeeded += 1
                successful_sources.append(source_name)
                fetched.extend(jobs)
        summary.jobs_fetched = len(fetched)

        processed = _process_jobs(fetched, config, geocoder)
        candidates_for_verification = [job for job in processed if job.status != JobStatus.REJECTED]
        await verify_jobs(candidates_for_verification, http, config)
        for job in processed:
            score_job(job, config)

    deduplicated = deduplicate_jobs(processed)
    from .dedupe import stable_job_key
    for job in deduplicated:
        job.id = stable_job_key(job)
    summary.jobs_after_dedupe = len(deduplicated)
    summary.jobs_active = sum(job.status == JobStatus.ACTIVE for job in deduplicated)
    summary.jobs_rejected = sum(job.status in {JobStatus.REJECTED, JobStatus.EXPIRED} for job in deduplicated)
    summary.jobs_review = sum(job.status == JobStatus.REVIEW for job in deduplicated)
    view_jobs = apply_view_filter(deduplicated, remote_only, near_tres_rios)

    result = PipelineResult(summary=summary, jobs=deduplicated, view_jobs=view_jobs)
    if dry_run:
        summary.finished_at = datetime.now(timezone.utc)
        return result

    assert database is not None
    new_keys = database.upsert_jobs(summary.run_id, deduplicated)
    expired_keys = database.mark_missing(
        summary.run_id,
        successful_sources,
        config.verification.consecutive_misses_to_expire,
    )
    all_jobs = database.load_jobs(include_expired=True)
    new_jobs = database.load_jobs_by_keys(new_keys)
    expired_jobs = database.load_jobs_by_keys(expired_keys)
    alert_jobs = send_alerts(new_jobs, config)
    if alert_jobs:
        # stable keys for alerts are deterministic and may be reconstructed safely.
        database.mark_alerted(stable_job_key(job) for job in alert_jobs)
    summary.new_high_priority = sum(
        job.match_score >= config.scoring.high_priority_threshold for job in new_jobs
    )
    exported = export_jobs(all_jobs, config)
    report_path = generate_report(all_jobs, config, new_jobs=new_jobs, expired_jobs=expired_jobs)
    summary.finished_at = datetime.now(timezone.utc)
    database.finish_run(summary)

    result.jobs = all_jobs
    result.view_jobs = apply_view_filter(all_jobs, remote_only, near_tres_rios)
    result.new_jobs = new_jobs
    result.expired_jobs = expired_jobs
    result.output_files = {name: str(path) for name, path in exported.items()}
    result.output_files["report"] = str(report_path)
    result.output_files["database"] = config.paths.database
    return result


async def test_source(config: AppConfig, source_name: str, max_pages: int = 1) -> list[JobPosting]:
    sources = select_sources(config, source_name)
    if not sources:
        raise ValueError(f"Source not found: {source_name}")
    source = sources[0]
    geocoder = Geocoder(config)
    async with AsyncHttpClient(config) as http:
        adapter = await build_source(SourceContext(source=source, app_config=config, http=http))
        jobs = await adapter.fetch(max_pages=max_pages)
        processed = _process_jobs(jobs, config, geocoder)
        await verify_jobs([job for job in processed if job.status != JobStatus.REJECTED], http, config)
        for job in processed:
            score_job(job, config)
        return deduplicate_jobs(processed)
