import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.schemas import JobResponse
from app.db.models import ApplicationPipelineItem, Job, KanbanStage
from app.db.session import get_db

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.get("/{job_id}", response_model=JobResponse)
def get_job(job_id: uuid.UUID, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    pipeline = (
        db.query(ApplicationPipelineItem, KanbanStage)
        .join(KanbanStage)
        .filter(ApplicationPipelineItem.canonical_fingerprint == job.canonical_fingerprint)
        .first()
    )
    return JobResponse(
        id=job.id,
        canonical_fingerprint=job.canonical_fingerprint,
        title=job.title,
        company=job.company,
        location_raw=job.location_raw,
        city=job.city,
        country_code=job.country_code,
        remote_type=job.remote_type,
        remote_scope=job.remote_scope,
        seniority=job.seniority,
        eligibility_flag=job.eligibility_flag,
        visa_sponsorship=job.visa_sponsorship,
        source=job.source,
        apply_url=job.apply_url,
        posted_at=job.posted_at,
        description_summary=job.description_summary,
        salary_min=job.salary_min,
        salary_max=job.salary_max,
        salary_currency=job.salary_currency,
        pipeline_status=pipeline[1].slug if pipeline else "not_saved",
        source_count=len(job.source_records),
    )
