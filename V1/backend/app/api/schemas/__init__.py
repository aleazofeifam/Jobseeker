from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class SearchCreateRequest(BaseModel):
    query: str = Field(min_length=1)
    filters: dict[str, Any] = Field(default_factory=dict)


class SearchResponse(BaseModel):
    id: UUID
    status: str
    query_text: str
    result_count: int = 0
    created_at: datetime


class SourceRunResponse(BaseModel):
    source: str
    status: str
    job_count: int
    duration_ms: int | None
    error_message: str | None


class JobResponse(BaseModel):
    id: UUID
    canonical_fingerprint: str
    title: str
    company: str
    location_raw: str | None
    city: str | None
    country_code: str | None
    remote_type: str
    remote_scope: str
    seniority: str
    eligibility_flag: str
    visa_sponsorship: str
    source: str
    apply_url: str | None
    posted_at: datetime | None
    description_summary: str | None
    salary_min: float | None
    salary_max: float | None
    salary_currency: str | None
    final_score: float | None = None
    personalized_score: float | None = None
    adjustments: list[dict] | None = None
    pipeline_status: str | None = None
    source_count: int = 1


class SearchDetailResponse(SearchResponse):
    source_runs: list[SourceRunResponse] = []
    results: list[JobResponse] = []


class PipelineItemCreate(BaseModel):
    job_id: UUID
    stage_slug: str = "saved"


class PipelineEventCreate(BaseModel):
    event_type: str
    notes: str | None = None
    metadata: dict[str, Any] | None = None
    stage_slug: str | None = None


class PipelineItemResponse(BaseModel):
    id: UUID
    canonical_fingerprint: str
    kanban_stage_slug: str
    frozen_snapshot: dict
    applied_at: datetime | None
    follow_up_date: datetime | None
    next_step: str | None
    user_notes: str | None
    position_in_stage: int


class CompanyMemoryUpdate(BaseModel):
    user_company_status: str | None = None
    user_notes: str | None = None
    aliases: list[str] | None = None
    sponsorship_signal: str | None = None
    remote_from_abroad_signal: str | None = None
