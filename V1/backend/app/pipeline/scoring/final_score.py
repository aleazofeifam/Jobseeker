from datetime import datetime, timezone

from app.connectors.types import NormalizedJobData


def freshness_score(posted_at: datetime | None) -> float:
    if not posted_at:
        return 0.3
    now = datetime.now(timezone.utc)
    if posted_at.tzinfo is None:
        posted_at = posted_at.replace(tzinfo=timezone.utc)
    days = max((now - posted_at).days, 0)
    if days <= 1:
        return 1.0
    if days <= 7:
        return 0.85
    if days <= 14:
        return 0.7
    if days <= 30:
        return 0.5
    return 0.2


def description_quality_score(job: NormalizedJobData) -> float:
    length = len(job.description_clean or "")
    if length >= 1500:
        return 1.0
    if length >= 500:
        return 0.7
    if length >= 100:
        return 0.4
    return 0.1


def filter_match_score(job: NormalizedJobData, filters: dict) -> float:
    score = 1.0
    if country := filters.get("country_code"):
        if job.country_code and job.country_code != country:
            score -= 0.4
    if remote := filters.get("remote_type"):
        if job.remote_type != remote and job.remote_type != "unknown":
            score -= 0.3
    if eligibility := filters.get("eligibility_flag"):
        if job.eligibility_flag != eligibility and job.eligibility_flag != "unknown":
            score -= 0.2
    exclude = filters.get("exclude_keywords") or []
    text = f"{job.title} {job.description_clean}".lower()
    for kw in exclude:
        if kw.lower() in text:
            score -= 0.5
    return max(min(score, 1.0), 0.0)


def compute_final_score(
    semantic: float,
    filter_match: float,
    freshness: float,
    description_quality: float,
    source_confidence: float,
) -> float:
    return (
        0.40 * semantic
        + 0.25 * filter_match
        + 0.15 * freshness
        + 0.10 * description_quality
        + 0.10 * source_confidence
    )


def rank_jobs(jobs: list[NormalizedJobData], filters: dict, semantic_scores: dict[str, float]) -> list[NormalizedJobData]:
    for job in jobs:
        sem = semantic_scores.get(job.canonical_fingerprint, 0.5)
        job.semantic_score = sem  # type: ignore[attr-defined]
        fresh = freshness_score(job.posted_at)
        desc_q = description_quality_score(job)
        filt = filter_match_score(job, filters)
        job.final_score = compute_final_score(sem, filt, fresh, desc_q, job.source_confidence_score)  # type: ignore[attr-defined]
        job.freshness_score = fresh  # type: ignore[attr-defined]
        job.filter_match_score = filt  # type: ignore[attr-defined]
        job.description_quality_score = desc_q  # type: ignore[attr-defined]
    return sorted(jobs, key=lambda j: getattr(j, "final_score", 0), reverse=True)
