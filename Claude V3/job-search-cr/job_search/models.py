"""Modelos de datos (Pydantic v2)."""
from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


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


class Status(StrEnum):
    ACTIVE = "active"
    EXPIRED = "expired"
    REJECTED = "rejected"
    REVIEW = "review"


class ContractModel(StrEnum):
    EMPLOYEE = "employee"
    CONTRACTOR = "contractor"
    EOR = "eor_probable"
    UNKNOWN = "unknown"


class RawJob(BaseModel):
    """Registro crudo tal como lo devuelve un conector, antes de enriquecer."""

    model_config = ConfigDict(extra="ignore")

    title: str
    application_url: str
    source_job_id: Optional[str] = None
    location_text: str = ""
    description: str = ""
    requirements: str = ""
    department: Optional[str] = None
    employment_type: Optional[str] = None
    workplace_hint: Optional[str] = None  # remote / hybrid / onsite si el ATS lo declara
    posted_date: Optional[date] = None
    closing_date: Optional[date] = None
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    salary_currency: Optional[str] = None
    compensation_period: Optional[str] = None
    commission_or_ote: Optional[str] = None
    employer_name: Optional[str] = None  # cuando la fuente es un board/recruiter
    recruiter_name: Optional[str] = None
    recruiter_company: Optional[str] = None
    remote_region_hint: Optional[str] = None


class JobPosting(BaseModel):
    """Modelo completo de una oportunidad, según especificación."""

    model_config = ConfigDict(use_enum_values=True)

    id: str
    source: str
    source_type: SourceType
    employer_name: str
    legal_employer_or_eor: Optional[str] = None
    title: str
    normalized_title: str
    department: Optional[str] = None
    seniority: Optional[str] = None
    employment_type: Optional[str] = None
    workplace_type: WorkplaceType = WorkplaceType.UNKNOWN
    country: Optional[str] = None
    city: Optional[str] = None
    location_text: str = ""
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    distance_from_tres_rios_km: Optional[float] = None
    estimated_commute_category: Optional[str] = None
    remote_region: Optional[str] = None
    costa_rica_eligible: Eligibility = Eligibility.REVIEW
    eligibility_reason: str = ""
    contractor_or_employee: ContractModel = ContractModel.UNKNOWN
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    salary_currency: Optional[str] = None
    compensation_period: Optional[str] = None
    commission_or_ote: Optional[str] = None
    description: str = ""
    requirements: str = ""
    technologies: list[str] = Field(default_factory=list)
    language_requirements: list[str] = Field(default_factory=list)
    posted_date: Optional[date] = None
    closing_date: Optional[date] = None
    first_seen: Optional[datetime] = None
    last_seen: Optional[datetime] = None
    application_url: str
    canonical_url: str
    source_job_id: Optional[str] = None
    recruiter_name: Optional[str] = None
    recruiter_company: Optional[str] = None
    match_score: int = 0
    location_score: int = 0
    role_score: int = 0
    industry_score: int = 0
    seniority_score: int = 0
    remote_eligibility_score: int = 0
    freshness_score: int = 0
    rejection_reason: Optional[str] = None
    status: Status = Status.ACTIVE

    def display_row(self) -> dict:
        """Fila lista para CSV/report (listas unidas, fechas en ISO)."""
        d = self.model_dump()
        d["technologies"] = "; ".join(self.technologies)
        d["language_requirements"] = "; ".join(self.language_requirements)
        for k in ("posted_date", "closing_date", "first_seen", "last_seen"):
            if d.get(k) is not None:
                d[k] = d[k].isoformat()
        return d
