from app.connectors.types import NormalizedJobData
from app.db.models import ApplicationPipelineItem, CompanyMemory


def apply_personalization(
    jobs: list[NormalizedJobData],
    pipeline_items: list[ApplicationPipelineItem],
    company_memories: list[CompanyMemory],
    enabled: bool = True,
) -> list[dict]:
    if not enabled:
        return [{"job": j, "personalized_score": getattr(j, "final_score", 0), "adjustments": []} for j in jobs]

    applied_fps = {p.canonical_fingerprint for p in pipeline_items if p.applied_at}
    company_status = {c.canonical_company_name: c for c in company_memories}
    results = []
    for job in jobs:
        base = getattr(job, "final_score", 0)
        adjustments: list[dict] = []
        score = base

        if job.canonical_fingerprint in applied_fps:
            adjustments.append({"reason": "exact_job_already_applied", "delta": -0.5})
            score -= 0.5

        memory = company_status.get(job.normalized_company)
        if memory:
            if memory.user_company_status == "avoid":
                adjustments.append({"reason": "company_avoid", "delta": -0.4})
                score -= 0.4
            elif memory.user_company_status in ("target", "favorite"):
                adjustments.append({"reason": "company_target", "delta": 0.15})
                score += 0.15
            if memory.remote_from_abroad_signal == "negative":
                adjustments.append({"reason": "remote_from_abroad_negative", "delta": -0.1})
                score -= 0.1

        results.append({"job": job, "personalized_score": max(score, 0), "adjustments": adjustments})
    results.sort(key=lambda x: x["personalized_score"], reverse=True)
    return results
