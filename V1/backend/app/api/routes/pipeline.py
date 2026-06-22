import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.schemas import CompanyMemoryUpdate, PipelineEventCreate, PipelineItemCreate, PipelineItemResponse
from app.db.models import ApplicationPipelineItem, CompanyMemory, Job, KanbanStage
from app.db.session import get_db
from app.pipeline.crm.events import append_event
from app.pipeline.crm.pipeline_service import mark_applied, save_job_to_pipeline

router = APIRouter(prefix="/api/pipeline", tags=["pipeline"])


@router.get("")
def list_pipeline(db: Session = Depends(get_db)):
    stages = db.query(KanbanStage).order_by(KanbanStage.position.asc()).all()
    result = []
    for stage in stages:
        items = (
            db.query(ApplicationPipelineItem)
            .filter(ApplicationPipelineItem.kanban_stage_id == stage.id)
            .order_by(ApplicationPipelineItem.position_in_stage.asc())
            .all()
        )
        result.append(
            {
                "stage": {"slug": stage.slug, "name": stage.name, "is_terminal": stage.is_terminal},
                "items": [
                    PipelineItemResponse(
                        id=i.id,
                        canonical_fingerprint=i.canonical_fingerprint,
                        kanban_stage_slug=stage.slug,
                        frozen_snapshot=i.frozen_snapshot,
                        applied_at=i.applied_at,
                        follow_up_date=i.follow_up_date,
                        next_step=i.next_step,
                        user_notes=i.user_notes,
                        position_in_stage=i.position_in_stage,
                    )
                    for i in items
                ],
            }
        )
    return result


@router.post("/items", response_model=PipelineItemResponse)
def create_pipeline_item(payload: PipelineItemCreate, db: Session = Depends(get_db)):
    job = db.get(Job, payload.job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    item = save_job_to_pipeline(db, job, payload.stage_slug)
    stage = db.get(KanbanStage, item.kanban_stage_id)
    return PipelineItemResponse(
        id=item.id,
        canonical_fingerprint=item.canonical_fingerprint,
        kanban_stage_slug=stage.slug if stage else payload.stage_slug,
        frozen_snapshot=item.frozen_snapshot,
        applied_at=item.applied_at,
        follow_up_date=item.follow_up_date,
        next_step=item.next_step,
        user_notes=item.user_notes,
        position_in_stage=item.position_in_stage,
    )


@router.post("/items/{item_id}/events")
def add_pipeline_event(item_id: uuid.UUID, payload: PipelineEventCreate, db: Session = Depends(get_db)):
    item = db.get(ApplicationPipelineItem, item_id)
    if not item:
        raise HTTPException(404, "Pipeline item not found")
    if payload.event_type == "applied":
        job = db.get(Job, item.canonical_job_id) if item.canonical_job_id else None
        result = mark_applied(db, item, job)
        if result.get("warning"):
            return result
    event = append_event(
        db,
        item,
        payload.event_type,
        notes=payload.notes,
        metadata=payload.metadata,
        stage_slug=payload.stage_slug,
    )
    return {"event_id": str(event.id), "item_id": str(item.id)}


@router.patch("/items/{item_id}/stage")
def move_stage(item_id: uuid.UUID, stage_slug: str, db: Session = Depends(get_db)):
    item = db.get(ApplicationPipelineItem, item_id)
    stage = db.query(KanbanStage).filter(KanbanStage.slug == stage_slug).first()
    if not item or not stage:
        raise HTTPException(404, "Item or stage not found")
    append_event(db, item, "stage_changed", metadata={"stage_slug": stage_slug}, stage_slug=stage_slug)
    return {"ok": True}


@router.get("/follow-ups")
def follow_ups(db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    items = (
        db.query(ApplicationPipelineItem)
        .filter(ApplicationPipelineItem.follow_up_date.isnot(None), ApplicationPipelineItem.follow_up_date <= now)
        .all()
    )
    return [{"id": str(i.id), "follow_up_date": i.follow_up_date, "snapshot": i.frozen_snapshot} for i in items]
