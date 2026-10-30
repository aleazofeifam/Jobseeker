from __future__ import annotations

from datetime import date

from .config import AppConfig
from .models import Eligibility, JobPosting, JobStatus, WorkplaceType
from .text import fold_text

ROLE_TERMS = [
    "enterprise account executive", "strategic account executive", "account executive",
    "account director", "sales director", "sales manager", "regional sales",
    "country manager", "head of sales", "customer success director", "customer success manager",
    "customer experience director", "strategic account manager", "partner sales",
    "channel sales", "business development director", "commercial director",
    "revenue operations", "sales operations", "professional services sales",
    "renewals manager", "customer support director", "contact center director",
    "site director", "operations director", "gerente de ventas", "director comercial",
    "gerente regional", "gerente de servicio al cliente", "director de experiencia del cliente",
    "gerente de cuentas", "gerente de exito del cliente",
]

INDUSTRY_TERMS = [
    "cloud", "saas", "enterprise software", "data platform", "analytics",
    "artificial intelligence", "generative ai", "cybersecurity", "observability",
    "devops", "database", "data warehouse", "data lakehouse", "crm", "erp",
    "fintech", "digital transformation", "customer experience technology",
]

SENIORITY_TERMS = ["manager", "senior manager", "director", "head", "regional", "strategic", "country manager", "vp", "vice president"]


def _proportional_score(text: str, terms: list[str], maximum: float, saturation: int) -> float:
    hits = sum(1 for term in terms if fold_text(term) in text)
    return round(min(maximum, maximum * hits / saturation), 2)


def score_job(job: JobPosting, config: AppConfig, today: date | None = None) -> JobPosting:
    today = today or date.today()
    text = fold_text(job.searchable_text())
    title = fold_text(job.title)

    role_hits = sum(1 for term in ROLE_TERMS if fold_text(term) in title)
    if role_hits:
        role_score = config.scoring.role_weight
    else:
        role_score = _proportional_score(text, ROLE_TERMS, config.scoring.role_weight, 4)

    industry_score = _proportional_score(text, INDUSTRY_TERMS, config.scoring.industry_weight, 4)
    seniority_score = _proportional_score(f"{title} {fold_text(job.seniority)}", SENIORITY_TERMS, config.scoring.seniority_weight, 2)

    location_score = 0.0
    location = fold_text(job.location_text)
    if job.workplace_type == WorkplaceType.REMOTE and job.costa_rica_eligible == Eligibility.YES:
        location_score = config.scoring.location_weight
    elif any(fold_text(place) in location for place in config.search.priority_1_locations):
        location_score = config.scoring.location_weight
    elif any(fold_text(place) in location for place in config.search.priority_2_locations):
        location_score = 13
    elif any(fold_text(place) in location for place in config.search.priority_3_locations):
        location_score = 10
    elif job.costa_rica_eligible == Eligibility.REVIEW:
        location_score = 7

    transferability = 0.0
    transfer_terms = ["microsoft", "azure", "databricks", "enterprise b2b", "enterprise accounts", "customer success", "sales leadership"]
    transferability = _proportional_score(text, transfer_terms, config.scoring.transferability_weight, 2)

    freshness = 3.0
    age_days: int | None = None
    if job.posted_date:
        age_days = max(0, (today - job.posted_date).days)
        freshness = 10 if age_days <= 7 else 8 if age_days <= 14 else 6 if age_days <= 30 else 3 if age_days <= 45 else 0

    score = role_score + industry_score + seniority_score + location_score + transferability + freshness

    bonuses = 0.0
    if "microsoft azure" in text or "azure" in text:
        bonuses += 8
    if any(term in text for term in ["databricks", "lakehouse", "apache spark", "data platform"]):
        bonuses += 8
    if any(term in text for term in ["snowflake", "aws", "amazon web services", "google cloud", "salesforce", "oracle", "sap", "servicenow"]):
        bonuses += 6
    if any(term in text for term in ["manage a team", "lead a team", "people manager", "team leadership", "direct reports", "liderar un equipo"]):
        bonuses += 5
    if any(term in text for term in ["latin america", "latam", "central america", "spanish latam"]):
        bonuses += 5
    if any(term in text for term in ["enterprise accounts", "fortune 500", "strategic accounts"]):
        bonuses += 4
    if any(term in text for term in ["customer retention", "expansion", "renewals", "adoption"]):
        bonuses += 3

    penalties = 0.0
    if any(term in title for term in ["sdr", "bdr", "sales development representative", "business development representative", "entry level", "junior"]):
        penalties += 25
    if any(term in title for term in ["software engineer", "developer", "data engineer", "machine learning engineer"]):
        penalties += 20
    if any(term in text for term in ["plant engineer", "manufacturing quality", "quality engineer", "production engineering"]):
        penalties += 20
    if job.costa_rica_eligible == Eligibility.NO:
        penalties += 30
    if job.verification_status in {"unverified", "error"}:
        penalties += 15
    if age_days is not None and age_days > 45:
        penalties += 10

    if job.status == JobStatus.EXPIRED or "us only" in text or "united states only" in text:
        score = 0
        job.status = JobStatus.EXPIRED if job.status == JobStatus.EXPIRED else JobStatus.REJECTED
        job.rejection_reason = job.rejection_reason or "Vacante expirada o restringida exclusivamente a Estados Unidos"
    else:
        score = max(0, min(100, score + bonuses - penalties))

    job.role_score = role_score
    job.industry_score = industry_score
    job.seniority_score = seniority_score
    job.location_score = location_score
    job.remote_eligibility_score = location_score
    job.transferability_score = transferability
    job.freshness_score = freshness
    job.match_score = round(score, 2)
    return job
