import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pgvector.sqlalchemy import Vector

from app.config import get_settings
from app.db.base import Base

EMBED_DIM = get_settings().embedding_dimension


class Search(Base):
    __tablename__ = "searches"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    query_text: Mapped[str] = mapped_column(Text, nullable=False)
    filters: Mapped[dict] = mapped_column(JSONB, default=dict)
    expanded_keywords: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="pending")
    error_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    result_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    source_runs: Mapped[list["SearchSourceRun"]] = relationship(back_populates="search")
    results: Mapped[list["SearchResult"]] = relationship(back_populates="search")


class SearchSourceRun(Base):
    __tablename__ = "search_source_runs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    search_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("searches.id", ondelete="CASCADE"))
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending")
    job_count: Mapped[int] = mapped_column(Integer, default=0)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    search: Mapped["Search"] = relationship(back_populates="source_runs")


class SearchResult(Base):
    __tablename__ = "search_results"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    search_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("searches.id", ondelete="CASCADE"))
    job_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"))
    duplicate_group_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    final_score: Mapped[float] = mapped_column(Float, default=0.0)
    personalized_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    personalization_adjustments: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    rank_position: Mapped[int | None] = mapped_column(Integer, nullable=True)

    search: Mapped["Search"] = relationship(back_populates="results")
    job: Mapped["Job"] = relationship(back_populates="search_results")


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    canonical_fingerprint: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    duplicate_group_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    normalized_title: Mapped[str] = mapped_column(String(512), nullable=False)
    company: Mapped[str] = mapped_column(String(256), nullable=False)
    normalized_company: Mapped[str] = mapped_column(String(256), nullable=False)
    location_raw: Mapped[str | None] = mapped_column(String(512), nullable=True)
    city: Mapped[str | None] = mapped_column(String(128), nullable=True)
    region: Mapped[str | None] = mapped_column(String(128), nullable=True)
    country: Mapped[str | None] = mapped_column(String(128), nullable=True)
    country_code: Mapped[str | None] = mapped_column(String(8), nullable=True)
    remote_type: Mapped[str] = mapped_column(String(32), default="unknown")
    remote_scope: Mapped[str] = mapped_column(String(32), default="unknown")
    employment_type: Mapped[str] = mapped_column(String(32), default="unknown")
    seniority: Mapped[str] = mapped_column(String(32), default="unknown")
    salary_min: Mapped[float | None] = mapped_column(Float, nullable=True)
    salary_max: Mapped[float | None] = mapped_column(Float, nullable=True)
    salary_currency: Mapped[str | None] = mapped_column(String(8), nullable=True)
    salary_period: Mapped[str | None] = mapped_column(String(32), nullable=True)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    discovered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    source_job_id: Mapped[str | None] = mapped_column(String(256), nullable=True)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    apply_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    description_clean: Mapped[str | None] = mapped_column(Text, nullable=True)
    description_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    requirements: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    benefits: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    language: Mapped[str | None] = mapped_column(String(16), nullable=True)
    visa_sponsorship: Mapped[str] = mapped_column(String(16), default="unknown")
    relocation_support: Mapped[str] = mapped_column(String(16), default="unknown")
    eligibility_flag: Mapped[str] = mapped_column(String(32), default="unknown")
    easy_apply: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    field_provenance: Mapped[dict] = mapped_column(JSONB, default=dict)
    semantic_score: Mapped[float] = mapped_column(Float, default=0.0)
    freshness_score: Mapped[float] = mapped_column(Float, default=0.0)
    filter_match_score: Mapped[float] = mapped_column(Float, default=0.0)
    description_quality_score: Mapped[float] = mapped_column(Float, default=0.0)
    source_confidence_score: Mapped[float] = mapped_column(Float, default=0.0)
    final_score: Mapped[float] = mapped_column(Float, default=0.0)
    is_stale: Mapped[bool] = mapped_column(Boolean, default=False)
    raw_payload: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    source_records: Mapped[list["JobSourceRecord"]] = relationship(back_populates="job")
    embedding: Mapped["JobEmbedding | None"] = relationship(back_populates="job", uselist=False)
    search_results: Mapped[list["SearchResult"]] = relationship(back_populates="job")


class JobSourceRecord(Base):
    __tablename__ = "job_source_records"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"))
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    source_job_id: Mapped[str | None] = mapped_column(String(256), nullable=True)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    apply_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw_payload: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    discovered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    job: Mapped["Job"] = relationship(back_populates="source_records")


class JobEmbedding(Base):
    __tablename__ = "job_embeddings"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), unique=True)
    model: Mapped[str] = mapped_column(String(128), nullable=False)
    vector = mapped_column(Vector(EMBED_DIM))

    job: Mapped["Job"] = relationship(back_populates="embedding")


class RawJobRecord(Base):
    __tablename__ = "raw_job_records"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ingestion_run_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("ingestion_runs.id"), nullable=True)
    search_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("searches.id"), nullable=True)
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class TargetCompany(Base):
    __tablename__ = "target_companies"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    ats: Mapped[str] = mapped_column(String(32), nullable=False)
    slug: Mapped[str] = mapped_column(String(128), nullable=False)
    category: Mapped[str | None] = mapped_column(String(64), nullable=True)
    stage: Mapped[str | None] = mapped_column(String(32), nullable=True)
    region: Mapped[str | None] = mapped_column(String(32), nullable=True)
    hires_sales: Mapped[bool] = mapped_column(Boolean, default=False)
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    ats_confidence: Mapped[str | None] = mapped_column(String(16), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    validation_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    job_count_last_seen: Mapped[int] = mapped_column(Integer, default=0)


class IngestionRun(Base):
    __tablename__ = "ingestion_runs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="running")
    companies_processed: Mapped[int] = mapped_column(Integer, default=0)
    jobs_ingested: Mapped[int] = mapped_column(Integer, default=0)
    errors: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class KanbanStage(Base):
    __tablename__ = "kanban_stages"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    slug: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    is_terminal: Mapped[bool] = mapped_column(Boolean, default=False)

    pipeline_items: Mapped[list["ApplicationPipelineItem"]] = relationship(back_populates="kanban_stage")


class CompanyMemory(Base):
    __tablename__ = "company_memory"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    canonical_company_name: Mapped[str] = mapped_column(String(256), unique=True, nullable=False)
    aliases: Mapped[list] = mapped_column(JSONB, default=list)
    user_company_status: Mapped[str] = mapped_column(String(32), default="neutral")
    user_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    relationship_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    known_recruiters: Mapped[list] = mapped_column(JSONB, default=list)
    sponsorship_signal: Mapped[str] = mapped_column(String(16), default="unknown")
    sponsorship_signal_source: Mapped[str] = mapped_column(String(16), default="unknown")
    remote_from_abroad_signal: Mapped[str] = mapped_column(String(16), default="unknown")
    remote_from_abroad_signal_source: Mapped[str] = mapped_column(String(16), default="unknown")
    previous_applications_count: Mapped[int] = mapped_column(Integer, default=0)
    last_application_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    pipeline_items: Mapped[list["ApplicationPipelineItem"]] = relationship(back_populates="company_memory")


class ApplicationPipelineItem(Base):
    __tablename__ = "application_pipeline_items"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    canonical_fingerprint: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    canonical_job_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("jobs.id"), nullable=True)
    company_memory_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("company_memory.id"), nullable=True)
    kanban_stage_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("kanban_stages.id"))
    application_status: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    user_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    applied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    follow_up_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    next_step: Mapped[str | None] = mapped_column(String(256), nullable=True)
    recruiter_name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    recruiter_email: Mapped[str | None] = mapped_column(String(256), nullable=True)
    contact_source: Mapped[str | None] = mapped_column(String(128), nullable=True)
    resume_version_used: Mapped[str | None] = mapped_column(String(128), nullable=True)
    cover_letter_version_used: Mapped[str | None] = mapped_column(String(128), nullable=True)
    application_url_used: Mapped[str | None] = mapped_column(Text, nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    frozen_snapshot: Mapped[dict] = mapped_column(JSONB, nullable=False)
    position_in_stage: Mapped[int] = mapped_column(Integer, default=0)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    kanban_stage: Mapped["KanbanStage"] = relationship(back_populates="pipeline_items")
    company_memory: Mapped["CompanyMemory | None"] = relationship(back_populates="pipeline_items")
    events: Mapped[list["ApplicationEvent"]] = relationship(back_populates="pipeline_item")


class ApplicationEvent(Base):
    __tablename__ = "application_events"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    pipeline_item_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("application_pipeline_items.id", ondelete="CASCADE"))
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    event_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    pipeline_item: Mapped["ApplicationPipelineItem"] = relationship(back_populates="events")


# ---------------------------------------------------------------------------
# Career Ops models (profile, evaluations, generated artifacts, triage,
# company research). Adapted from career-ops-plugin (see ATTRIBUTION.md).
# ---------------------------------------------------------------------------


class UserProfile(Base):
    __tablename__ = "user_profiles"

    # Single-user MVP: there is at most one profile row.
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    raw_resume: Mapped[str | None] = mapped_column(Text, nullable=True)
    structured: Mapped[dict] = mapped_column(JSONB, default=dict)
    target_roles: Mapped[list] = mapped_column(JSONB, default=list)
    archetype: Mapped[str | None] = mapped_column(String(64), nullable=True)
    location_prefs: Mapped[dict] = mapped_column(JSONB, default=dict)
    salary_min: Mapped[float | None] = mapped_column(Float, nullable=True)
    salary_target: Mapped[float | None] = mapped_column(Float, nullable=True)
    salary_currency: Mapped[str | None] = mapped_column(String(8), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class ResumeVersion(Base):
    __tablename__ = "resume_versions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    label: Mapped[str] = mapped_column(String(256), nullable=False)
    content_md: Mapped[str] = mapped_column(Text, nullable=False)
    is_base: Mapped[bool] = mapped_column(Boolean, default=False)
    source_job_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("jobs.id", ondelete="SET NULL"), nullable=True)
    keywords_matched: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    model: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class JobEvaluation(Base):
    __tablename__ = "job_evaluations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    grade: Mapped[str] = mapped_column(String(2), nullable=False)
    label: Mapped[str | None] = mapped_column(String(64), nullable=True)
    archetype: Mapped[str | None] = mapped_column(String(64), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    sections: Mapped[dict] = mapped_column(JSONB, default=dict)
    model: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class TriageResult(Base):
    __tablename__ = "triage_results"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    search_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("searches.id", ondelete="CASCADE"), nullable=True)
    job_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    quick_score: Mapped[float] = mapped_column(Float, nullable=False)
    dimensions: Mapped[dict] = mapped_column(JSONB, default=dict)
    recommendation: Mapped[str] = mapped_column(String(16), default="maybe")
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="triaged")
    model: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class GeneratedArtifact(Base):
    __tablename__ = "generated_artifacts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    artifact_type: Mapped[str] = mapped_column(String(32), nullable=False)
    pipeline_item_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("application_pipeline_items.id", ondelete="CASCADE"), nullable=True
    )
    job_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("jobs.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str | None] = mapped_column(String(256), nullable=True)
    content_md: Mapped[str] = mapped_column(Text, nullable=False)
    artifact_metadata: Mapped[dict] = mapped_column(JSONB, default=dict)
    model: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CompanyResearchBrief(Base):
    __tablename__ = "company_research_briefs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_memory_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("company_memory.id", ondelete="CASCADE"), nullable=True
    )
    company_name: Mapped[str] = mapped_column(String(256), nullable=False)
    brief: Mapped[dict] = mapped_column(JSONB, default=dict)
    sources: Mapped[list] = mapped_column(JSONB, default=list)
    model: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
