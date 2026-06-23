import re
from datetime import datetime, timezone

from app.connectors.types import NormalizedJobData, RawJobPayload
from app.pipeline.inference.eligibility import infer_eligibility_fields
from app.utils.country_codes import extract_country_from_location, normalize_country_code
from app.utils.fingerprint import compute_canonical_fingerprint, normalize_text
from app.utils.text_clean import clean_description, summarize_description

SOURCE_CONFIDENCE = {
    "greenhouse": 1.0,
    "lever": 1.0,
    "ashby": 1.0,
    "remotive": 0.7,
    "arbeitnow": 0.7,
    "jobspy": 0.3,
    "usajobs": 0.5,
}


def infer_remote_type(text: str) -> str:
    t = text.lower()
    if "hybrid" in t:
        return "hybrid"
    if "remote" in t or "work from home" in t:
        return "remote"
    if "on-site" in t or "onsite" in t or "in-office" in t:
        return "onsite"
    return "unknown"


def infer_seniority(title: str) -> str:
    t = title.lower()
    for level, patterns in {
        "intern": ["intern"],
        "junior": ["junior", "jr"],
        "mid": ["mid-level", "associate"],
        "senior": ["senior", "sr"],
        "lead": ["lead", "staff"],
        "manager": ["manager"],
        "director": ["director"],
        "vp": ["vp", "vice president"],
        "executive": ["chief", "ceo", "cro"],
    }.items():
        if any(p in t for p in patterns):
            return level
    return "unknown"


def _coerce_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def _clamp_str(value: str | None, max_len: int) -> str | None:
    if not value:
        return None
    return value[:max_len] if len(value) > max_len else value


def normalize_raw_job(raw: RawJobPayload) -> NormalizedJobData:
    title = _clamp_str(raw.title or "", 512) or ""
    company = _clamp_str(raw.company or "", 256) or ""
    location = _clamp_str(raw.location_raw or "", 512) or ""
    country_code = raw.country_code or extract_country_from_location(location) or normalize_country_code(raw.country)
    city = raw.city
    if not city and location:
        parts = [p.strip() for p in location.split(",")]
        if parts:
            city = _clamp_str(parts[0], 128)
    elif city:
        city = _clamp_str(city, 128)
    description_clean = clean_description(raw.description)
    combined = f"{title} {location} {description_clean}"
    remote_type = raw.remote_type if raw.remote_type != "unknown" else infer_remote_type(combined)
    eligibility = infer_eligibility_fields(description_clean, location, remote_type)
    normalized_title = normalize_text(title)
    normalized_company = normalize_text(company)
    fingerprint = compute_canonical_fingerprint(company, title, country_code, city)

    return NormalizedJobData(
        canonical_fingerprint=fingerprint,
        title=title,
        normalized_title=normalized_title,
        company=company,
        normalized_company=normalized_company,
        location_raw=location or None,
        city=city,
        region=raw.region,
        country=raw.country,
        country_code=country_code,
        remote_type=remote_type,
        remote_scope=eligibility["remote_scope"],
        employment_type=raw.employment_type or "unknown",
        seniority=raw.seniority if raw.seniority != "unknown" else infer_seniority(title),
        salary_min=raw.salary_min,
        salary_max=raw.salary_max,
        salary_currency=raw.salary_currency,
        salary_period=raw.salary_period,
        posted_at=_coerce_utc(raw.posted_at),
        source=raw.source,
        source_job_id=raw.source_job_id,
        source_url=raw.source_url,
        apply_url=raw.apply_url,
        description=raw.description,
        description_clean=description_clean,
        description_summary=summarize_description(description_clean),
        visa_sponsorship=eligibility["visa_sponsorship"],
        relocation_support=eligibility["relocation_support"],
        eligibility_flag=eligibility["eligibility_flag"],
        easy_apply=raw.easy_apply,
        field_provenance=eligibility["field_provenance"],
        source_confidence_score=SOURCE_CONFIDENCE.get(raw.source, 0.5),
        raw_payload=raw.raw_payload,
        source_records=[
            {
                "source": raw.source,
                "source_job_id": raw.source_job_id,
                "source_url": raw.source_url,
                "apply_url": raw.apply_url,
            }
        ],
    )
