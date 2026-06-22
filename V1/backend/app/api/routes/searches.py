import csv
import io
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.schemas import (
    JobResponse,
    PipelineEventCreate,
    PipelineItemCreate,
    PipelineItemResponse,
    SearchCreateRequest,
    SearchDetailResponse,
    SearchResponse,
    SourceRunResponse,
)
from app.db.models import ApplicationPipelineItem, Job, KanbanStage, Search, SearchResult, SearchSourceRun
from app.db.session import get_db
from app.pipeline.crm.pipeline_service import mark_applied, save_job_to_pipeline
from app.pipeline.crm.events import append_event
from app.workers.tasks_search import execute_search_task

router = APIRouter(prefix="/api/searches", tags=["searches"])


@router.post("", response_model=SearchResponse)
def create_search(payload: SearchCreateRequest, db: Session = Depends(get_db)):
    search = Search(id=uuid.uuid4(), query_text=payload.query, filters=payload.filters)
    db.add(search)
    db.commit()
    db.refresh(search)
    execute_search_task.delay(str(search.id))
    return SearchResponse(
        id=search.id,
        status=search.status,
        query_text=search.query_text,
        result_count=search.result_count,
        created_at=search.created_at,
    )


@router.get("/{search_id}", response_model=SearchDetailResponse)
def get_search(search_id: uuid.UUID, db: Session = Depends(get_db)):
    search = db.get(Search, search_id)
    if not search:
        raise HTTPException(404, "Search not found")
    runs = db.query(SearchSourceRun).filter(SearchSourceRun.search_id == search.id).all()
    results = (
        db.query(SearchResult, Job)
        .join(Job, SearchResult.job_id == Job.id)
        .filter(SearchResult.search_id == search.id)
        .order_by(SearchResult.rank_position.asc())
        .all()
    )
    job_responses = []
    for sr, job in results:
        pipeline = (
            db.query(ApplicationPipelineItem, KanbanStage)
            .join(KanbanStage)
            .filter(ApplicationPipelineItem.canonical_fingerprint == job.canonical_fingerprint)
            .first()
        )
        job_responses.append(
            JobResponse(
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
                final_score=sr.final_score,
                personalized_score=sr.personalized_score,
                adjustments=sr.personalization_adjustments,
                pipeline_status=pipeline[1].slug if pipeline else "not_saved",
                source_count=len(job.source_records),
            )
        )
    return SearchDetailResponse(
        id=search.id,
        status=search.status,
        query_text=search.query_text,
        result_count=search.result_count,
        created_at=search.created_at,
        source_runs=[
            SourceRunResponse(
                source=r.source,
                status=r.status,
                job_count=r.job_count,
                duration_ms=r.duration_ms,
                error_message=r.error_message,
            )
            for r in runs
        ],
        results=job_responses,
    )


@router.get("/{search_id}/export")
def export_search_csv(search_id: uuid.UUID, db: Session = Depends(get_db)):
    detail = get_search(search_id, db)
    output = io.StringIO()
    writer = csv.DictWriter(
        output,
        fieldnames=["title", "company", "country_code", "remote_type", "eligibility_flag", "score", "apply_url"],
    )
    writer.writeheader()
    for job in detail.results:
        writer.writerow(
            {
                "title": job.title,
                "company": job.company,
                "country_code": job.country_code,
                "remote_type": job.remote_type,
                "eligibility_flag": job.eligibility_flag,
                "score": job.personalized_score or job.final_score,
                "apply_url": job.apply_url,
            }
        )
    from fastapi.responses import PlainTextResponse

    return PlainTextResponse(output.getvalue(), media_type="text/csv")
