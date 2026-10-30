from __future__ import annotations

import asyncio
from collections import defaultdict
from datetime import date, datetime, timezone

from .config import AppConfig
from .http import AsyncHttpClient
from .models import JobPosting, JobStatus
from .text import fold_text

EXPIRED_PHRASES = [
    "job expired",
    "no longer available",
    "position closed",
    "position has been filled",
    "this job is no longer accepting applications",
    "vacancy closed",
    "job not found",
    "404 not found",
]
APPLY_INDICATORS = [
    "apply now",
    "apply for this job",
    "submit application",
    "job application",
    "aplicar ahora",
    "enviar solicitud",
    "application form",
]


async def verify_job(job: JobPosting, http: AsyncHttpClient, config: AppConfig) -> JobPosting:
    now = datetime.now(timezone.utc)
    if job.closing_date and job.closing_date < date.today():
        job.status = JobStatus.EXPIRED
        job.verification_status = "expired"
        job.rejection_reason = "La fecha de cierre ya pasó"
        job.verification_checked_at = now
        return job
    try:
        response = await http.request(
            "GET",
            job.application_url,
            rate_limit_per_second=0.5,
            check_robots=False,
            headers={"Accept": "text/html,application/xhtml+xml,application/json"},
        )
        text = fold_text(response.text[:500_000])
        if any(phrase in text for phrase in EXPIRED_PHRASES):
            job.status = JobStatus.EXPIRED
            job.verification_status = "expired"
            job.rejection_reason = "La página indica que la vacante cerró o expiró"
        elif config.verification.require_apply_indicator and not any(indicator in text for indicator in APPLY_INDICATORS):
            job.verification_status = "unverified"
        else:
            job.verification_status = "active"
            if job.status == JobStatus.REVIEW and job.costa_rica_eligible.value == "yes":
                job.status = JobStatus.ACTIVE
        job.canonical_url = str(response.url)
    except Exception:
        job.verification_status = "error"
    job.verification_checked_at = now
    return job


async def verify_jobs(jobs: list[JobPosting], http: AsyncHttpClient, config: AppConfig) -> list[JobPosting]:
    if not config.verification.enabled:
        for job in jobs:
            job.verification_status = "not_checked"
        return jobs

    by_source: dict[str, list[JobPosting]] = defaultdict(list)
    for job in jobs:
        by_source[job.source].append(job)

    selected: list[JobPosting] = []
    selected_ids: set[int] = set()
    for source_jobs in by_source.values():
        ranked = sorted(source_jobs, key=lambda item: item.match_score, reverse=True)
        for job in ranked[: config.verification.max_jobs_per_source]:
            selected.append(job)
            selected_ids.add(id(job))
    for job in jobs:
        if id(job) not in selected_ids:
            job.verification_status = "not_checked"

    semaphore = asyncio.Semaphore(config.http.concurrency)

    async def guarded(job: JobPosting) -> JobPosting:
        async with semaphore:
            return await verify_job(job, http, config)

    await asyncio.gather(*(guarded(job) for job in selected))
    return jobs
