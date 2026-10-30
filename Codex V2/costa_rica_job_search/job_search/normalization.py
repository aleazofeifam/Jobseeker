from __future__ import annotations

import re
from datetime import date, datetime, timezone
from typing import Any

from dateutil import parser as date_parser

from .models import JobPosting, WorkplaceType
from .text import canonicalize_url, extract_languages, extract_technologies, fold_text, normalize_title


def parse_date(value: Any) -> date | None:
    if value in (None, "", 0):
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, (int, float)):
        # Lever uses epoch milliseconds.
        timestamp = float(value)
        if timestamp > 10_000_000_000:
            timestamp /= 1000
        return datetime.fromtimestamp(timestamp, tz=timezone.utc).date()
    try:
        parsed: datetime = date_parser.parse(str(value))
        return parsed.date()
    except (ValueError, TypeError, OverflowError):
        return None


def infer_workplace_type(text: str) -> WorkplaceType:
    value = fold_text(text)
    if re.search(r"\b(hybrid|hibrid[oa])\b", value):
        return WorkplaceType.HYBRID
    if re.search(r"\b(remote|remoto|work from home|distributed|anywhere)\b", value):
        return WorkplaceType.REMOTE
    if re.search(r"\b(on[- ]?site|presencial|office based|in office)\b", value):
        return WorkplaceType.ONSITE
    return WorkplaceType.UNKNOWN


def infer_seniority(title: str, description: str = "") -> str | None:
    value = fold_text(f"{title} {description[:1000]}")
    levels = [
        ("executive", ["vice president", "vp ", "chief ", "c-level"]),
        ("director", ["director", "head of", "country manager", "site director"]),
        ("senior_manager", ["senior manager", "regional manager", "general manager"]),
        ("manager", ["manager", "gerente"]),
        ("senior_individual_contributor", ["senior", "strategic", "enterprise", "principal"]),
        ("entry_level", ["junior", "entry level", "associate", "sdr", "bdr"]),
    ]
    for level, terms in levels:
        if any(term in value for term in terms):
            return level
    return None


def infer_employment_relationship(text: str) -> tuple[str | None, str | None]:
    value = fold_text(text)
    eor = None
    relationship = None
    if any(term in value for term in ["employer of record", "eor", "deel", "remote.com", "oyster"]):
        eor = "Probable Employer of Record (verify contract entity)"
    if any(term in value for term in ["independent contractor", "contractor", "b2b contract", "contract basis"]):
        relationship = "contractor"
    elif any(term in value for term in ["full-time employee", "permanent employee", "employment contract"]):
        relationship = "employee"
    return relationship, eor


def normalize_job(job: JobPosting, technology_keywords: list[str]) -> JobPosting:
    job.normalized_title = normalize_title(job.title)
    job.canonical_url = canonicalize_url(job.canonical_url or job.application_url)
    combined = job.searchable_text()
    if job.workplace_type == WorkplaceType.UNKNOWN:
        job.workplace_type = infer_workplace_type(f"{job.location_text or ''} {combined[:3000]}")
    if not job.seniority:
        job.seniority = infer_seniority(job.title, job.description or "")
    if not job.technologies:
        job.technologies = extract_technologies(combined, technology_keywords)
    if not job.language_requirements:
        job.language_requirements = extract_languages(combined)
    relationship, eor = infer_employment_relationship(combined)
    job.contractor_or_employee = job.contractor_or_employee or relationship
    job.legal_employer_or_eor = job.legal_employer_or_eor or eor
    return job
