from __future__ import annotations

from datetime import date, datetime, timezone
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SourceType(StrEnum):
    EMPLOYER = "employer"
    RECRUITER = "recruiter"
    TALENT_NETWORK = "talent_network"
    JOB_BOARD = "job_board"


class WorkplaceType(StrEnum):
    ONSITE = "onsite"
    HYBRID = "hybrid"
    REMOTE = "remote"
    UNKNOWN = "unknown"


class Eligibility(StrEnum):
    YES = "yes"
    NO = "no"
    REVIEW = "review"


class JobStatus(StrEnum):
    ACTIVE = "active"
    EXPIRED = "expired"
    REJECTED = "rejected"
    REVIEW = "review"


class JobPosting(BaseModel):
    """Canonical representation used by all source adapters and exports."""

    model_config = ConfigDict(str_strip_whitespace=True, validate_assignment=True)

    id: str | None = None
    source: str
    source_type: SourceType
    employer_name: str | None = None
    legal_employer_or_eor: str | None = None
    title: str
    normalized_title: str | None = None
    department: str | None = None
    seniority: str | None = None
    employment_type: str | None = None
    workplace_type: WorkplaceType = WorkplaceType.UNKNOWN
    country: str | None = None
    city: str | None = None
    location_text: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    distance_from_tres_rios_km: float | None = None
    estimated_commute_category: str | None = None
    remote_region: str | None = None
    costa_rica_eligible: Eligibility = Eligibility.REVIEW
    eligibility_reason: str | None = None
    contractor_or_employee: str | None = None
    salary_min: float | None = None
    salary_max: float | None = None
    salary_currency: str | None = None
    compensation_period: str | None = None
    commission_or_ote: str | None = None
    description: str | None = None
    requirements: str | None = None
    technologies: list[str] = Field(default_factory=list)
    language_requirements: list[str] = Field(default_factory=list)
    posted_date: date | None = None
    closing_date: date | None = None
    first_seen: datetime = Field(default_factory=utcnow)
    last_seen: datetime = Field(default_factory=utcnow)
    application_url: str
    canonical_url: str | None = None
    source_job_id: str | None = None
    recruiter_name: str | None = None
    recruiter_company: str | None = None
    match_score: float = 0.0
    location_score: float = 0.0
    role_score: float = 0.0
    industry_score: float = 0.0
    seniority_score: float = 0.0
    remote_eligibility_score: float = 0.0
    transferability_score: float = 0.0
    freshness_score: float = 0.0
    rejection_reason: str | None = None
    status: JobStatus = JobStatus.REVIEW
    verification_status: str | None = None
    verification_checked_at: datetime | None = None
    secondary_sources: list[str] = Field(default_factory=list)
    alternate_urls: list[str] = Field(default_factory=list)
    raw: dict[str, Any] = Field(default_factory=dict, exclude=True)

    @field_validator("application_url", "canonical_url", mode="before")
    @classmethod
    def stringify_urls(cls, value: Any) -> Any:
        if isinstance(value, HttpUrl):
            return str(value)
        return value

    @field_validator("salary_min", "salary_max", "match_score", mode="before")
    @classmethod
    def finite_numbers(cls, value: Any) -> Any:
        if value in ("", "not published", "no publicado"):
            return None
        return value

    def searchable_text(self) -> str:
        parts = [
            self.title,
            self.department or "",
            self.description or "",
            self.requirements or "",
            self.location_text or "",
            " ".join(self.technologies),
        ]
        return " ".join(parts).lower()

    def export_dict(self) -> dict[str, Any]:
        data = self.model_dump(exclude={"raw"}, mode="json")
        data["technologies"] = "; ".join(self.technologies)
        data["language_requirements"] = "; ".join(self.language_requirements)
        data["secondary_sources"] = "; ".join(self.secondary_sources)
        data["alternate_urls"] = "; ".join(self.alternate_urls)
        return data


class RunSummary(BaseModel):
    run_id: str
    started_at: datetime
    finished_at: datetime | None = None
    sources_attempted: int = 0
    sources_succeeded: int = 0
    sources_failed: int = 0
    jobs_fetched: int = 0
    jobs_after_dedupe: int = 0
    jobs_active: int = 0
    jobs_rejected: int = 0
    jobs_review: int = 0
    new_high_priority: int = 0
    errors: list[str] = Field(default_factory=list)
