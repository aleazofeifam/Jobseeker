from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.db.models import ApplicationEvent, ApplicationPipelineItem, KanbanStage
from app.utils.enums import ApplicationEventType


STAGE_EVENT_MAP = {
    ApplicationEventType.SAVED: "saved",
    ApplicationEventType.MARKED_INTERESTED: "interested",
    ApplicationEventType.APPLIED: "applied",
    ApplicationEventType.RECRUITER_CONTACTED: "recruiter-contacted",
    ApplicationEventType.INTERVIEW_SCHEDULED: "interviewing",
    ApplicationEventType.INTERVIEW_COMPLETED: "interviewing",
    ApplicationEventType.ASSESSMENT_RECEIVED: "take-home-assessment",
    ApplicationEventType.OFFER_RECEIVED: "offer",
    ApplicationEventType.REJECTED: "rejected",
    ApplicationEventType.ARCHIVED: "archived",
}


def append_event(
    db: Session,
    item: ApplicationPipelineItem,
    event_type: str,
    notes: str | None = None,
    metadata: dict | None = None,
    stage_slug: str | None = None,
) -> ApplicationEvent:
    event = ApplicationEvent(
        pipeline_item_id=item.id,
        event_type=event_type,
        notes=notes,
        metadata_=metadata,
        event_date=datetime.now(timezone.utc),
    )
    db.add(event)
    if stage_slug:
        stage = db.query(KanbanStage).filter(KanbanStage.slug == stage_slug).first()
        if stage:
            item.kanban_stage_id = stage.id
    project_item_from_events(db, item)
    db.commit()
    db.refresh(event)
    return event


def project_item_from_events(db: Session, item: ApplicationPipelineItem) -> None:
    events = (
        db.query(ApplicationEvent)
        .filter(ApplicationEvent.pipeline_item_id == item.id)
        .order_by(ApplicationEvent.event_date.asc())
        .all()
    )
    applied_stage_slugs = {"applied", "recruiter-contacted", "interviewing", "take-home-assessment", "offer"}
    for event in events:
        slug = STAGE_EVENT_MAP.get(event.event_type)  # type: ignore[arg-type]
        if slug:
            stage = db.query(KanbanStage).filter(KanbanStage.slug == slug).first()
            if stage:
                item.kanban_stage_id = stage.id
        if event.event_type == ApplicationEventType.APPLIED:
            item.applied_at = event.event_date
        if event.event_type == ApplicationEventType.FOLLOW_UP_SCHEDULED and event.metadata_:
            item.follow_up_date = event.metadata_.get("follow_up_date")
        if event.event_type == ApplicationEventType.NOTE_ADDED and event.notes:
            item.user_notes = (item.user_notes or "") + "\n" + event.notes
    stage = db.query(KanbanStage).filter(KanbanStage.id == item.kanban_stage_id).first()
    if stage and stage.slug in applied_stage_slugs and not item.applied_at:
        item.applied_at = datetime.now(timezone.utc)
