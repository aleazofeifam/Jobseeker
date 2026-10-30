from __future__ import annotations

import hashlib
from collections import defaultdict

from rapidfuzz import fuzz

from .models import JobPosting, SourceType
from .text import fold_text, normalize_company

SOURCE_PRIORITY = {
    SourceType.EMPLOYER: 4,
    SourceType.RECRUITER: 3,
    SourceType.TALENT_NETWORK: 2,
    SourceType.JOB_BOARD: 1,
}


def stable_job_key(job: JobPosting) -> str:
    employer = normalize_company(job.employer_name)
    title = job.normalized_title or fold_text(job.title)
    location = fold_text(job.location_text)
    if job.source_job_id and employer:
        raw = f"ats:{employer}:{fold_text(job.source_job_id)}"
    else:
        raw = f"job:{employer}:{title}:{location}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _description_similarity(left: JobPosting, right: JobPosting) -> float:
    left_text = fold_text((left.description or "")[:6000])
    right_text = fold_text((right.description or "")[:6000])
    if not left_text or not right_text:
        return 0.0
    return float(fuzz.token_set_ratio(left_text, right_text))


def _same_job(left: JobPosting, right: JobPosting) -> bool:
    if normalize_company(left.employer_name) != normalize_company(right.employer_name):
        return False
    if left.source_job_id and right.source_job_id and fold_text(left.source_job_id) == fold_text(right.source_job_id):
        return True
    title_similarity = fuzz.token_set_ratio(left.normalized_title or left.title, right.normalized_title or right.title)
    location_similarity = fuzz.token_set_ratio(left.location_text or "", right.location_text or "")
    description_similarity = _description_similarity(left, right)
    return title_similarity >= 92 and (location_similarity >= 78 or not left.location_text or not right.location_text) and description_similarity >= 75


def _prefer(left: JobPosting, right: JobPosting) -> tuple[JobPosting, JobPosting]:
    left_rank = SOURCE_PRIORITY[left.source_type]
    right_rank = SOURCE_PRIORITY[right.source_type]
    if right_rank > left_rank:
        return right, left
    if left_rank == right_rank:
        left_quality = bool(left.description) + bool(left.posted_date) + bool(left.location_text)
        right_quality = bool(right.description) + bool(right.posted_date) + bool(right.location_text)
        if right_quality > left_quality:
            return right, left
    return left, right


def _merge(primary: JobPosting, secondary: JobPosting) -> JobPosting:
    if secondary.source not in primary.secondary_sources:
        primary.secondary_sources.append(secondary.source)
    for url in [secondary.canonical_url, secondary.application_url]:
        if url and url not in primary.alternate_urls and url not in {primary.canonical_url, primary.application_url}:
            primary.alternate_urls.append(url)
    for tech in secondary.technologies:
        if tech not in primary.technologies:
            primary.technologies.append(tech)
    if not primary.salary_min and secondary.salary_min:
        primary.salary_min = secondary.salary_min
        primary.salary_max = secondary.salary_max
        primary.salary_currency = secondary.salary_currency
        primary.compensation_period = secondary.compensation_period
    if not primary.recruiter_company and secondary.source_type != SourceType.EMPLOYER:
        primary.recruiter_company = secondary.recruiter_company or secondary.source
    return primary


def deduplicate_jobs(jobs: list[JobPosting]) -> list[JobPosting]:
    groups: dict[str, list[JobPosting]] = defaultdict(list)
    for job in jobs:
        groups[normalize_company(job.employer_name)].append(job)

    deduplicated: list[JobPosting] = []
    for company_jobs in groups.values():
        company_output: list[JobPosting] = []
        for candidate in company_jobs:
            duplicate_index = next((index for index, existing in enumerate(company_output) if _same_job(existing, candidate)), None)
            if duplicate_index is None:
                company_output.append(candidate)
                continue
            preferred, secondary = _prefer(company_output[duplicate_index], candidate)
            company_output[duplicate_index] = _merge(preferred, secondary)
        deduplicated.extend(company_output)
    return deduplicated
