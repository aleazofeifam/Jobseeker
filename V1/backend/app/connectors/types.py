from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from app.utils.enums import ConnectorId


@dataclass
class RawJobPayload:
    source: str
    source_job_id: str | None
    title: str
    company: str
    location_raw: str | None = None
    city: str | None = None
    region: str | None = None
    country: str | None = None
    country_code: str | None = None
    remote_type: str = "unknown"
    employment_type: str = "unknown"
    seniority: str = "unknown"
    salary_min: float | None = None
    salary_max: float | None = None
    salary_currency: str | None = None
    salary_period: str | None = None
    posted_at: datetime | None = None
    description: str | None = None
    source_url: str | None = None
    apply_url: str | None = None
    easy_apply: bool | None = None
    raw_payload: dict[str, Any] = field(default_factory=dict)


@dataclass
class ConnectorSearchInput:
    keywords: str = ""
    location: str | None = None
    country_code: str | None = None
    remote_type: str | None = None
    posted_within_hours: int | None = None
    limit: int = 100
    include_keywords: list[str] = field(default_factory=list)
    exclude_keywords: list[str] = field(default_factory=list)
    company_slugs: list[dict[str, str]] = field(default_factory=list)


@dataclass
class ConnectorResult:
    source: str
    status: str
    jobs: list[RawJobPayload]
    error: dict[str, Any] | None = None
    duration_ms: int = 0


@dataclass
class NormalizedJobData:
    canonical_fingerprint: str
    title: str
    normalized_title: str
    company: str
    normalized_company: str
    location_raw: str | None
    city: str | None
    region: str | None
    country: str | None
    country_code: str | None
    remote_type: str
    remote_scope: str
    employment_type: str
    seniority: str
    salary_min: float | None
    salary_max: float | None
    salary_currency: str | None
    salary_period: str | None
    posted_at: datetime | None
    source: str
    source_job_id: str | None
    source_url: str | None
    apply_url: str | None
    description: str | None
    description_clean: str | None
    description_summary: str | None
    visa_sponsorship: str
    relocation_support: str
    eligibility_flag: str
    easy_apply: bool | None
    field_provenance: dict[str, str]
    source_confidence_score: float
    raw_payload: dict | None = None
    source_records: list[dict] = field(default_factory=list)
    duplicate_group_id: str | None = None
    semantic_score: float = 0.0
    freshness_score: float = 0.0
    filter_match_score: float = 0.0
    description_quality_score: float = 0.0
    final_score: float = 0.0
