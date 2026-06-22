import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.db.models import ApplicationPipelineItem, CompanyMemory, Job, KanbanStage
from app.pipeline.crm.company_identity import canonical_company_key, resolve_company_memory
from app.pipeline.crm.duplicate_apply_check import check_already_applied
from app.pipeline.crm.events import append_event
from app.utils.enums import ApplicationEventType
from app.utils.fingerprint import normalize_text


def get_or_create_company_memory(db: Session, company: str) -> CompanyMemory:
    existing = resolve_company_memory(db, company)
    if existing:
        if company not in (existing.aliases or []):
            existing.aliases = [*(existing.aliases or []), company]
            db.commit()
        return existing
    memory = CompanyMemory(
        id=uuid.uuid4(),
        canonical_company_name=canonical_company_key(company),
        aliases=[company],
    )
    db.add(memory)
    db.commit()
    db.refresh(memory)
    return memory


def build_frozen_snapshot(job: Job, source_urls: list[str] | None = None) -> dict:
    return {
        "title": job.title,
        "company": job.company,
        "description": job.description_clean,
        "apply_url": job.apply_url,
        "source_urls": source_urls or ([job.source_url] if job.source_url else []),
        "location": job.location_raw,
        "remote_scope": job.remote_scope,
        "eligibility_flag": job.eligibility_flag,
        "captured_at": datetime.now(timezone.utc).isoformat(),
    }


def save_job_to_pipeline(db: Session, job: Job, stage_slug: str = "saved") -> ApplicationPipelineItem:
    existing = (
        db.query(ApplicationPipelineItem)
        .filter(ApplicationPipelineItem.canonical_fingerprint == job.canonical_fingerprint)
        .first()
    )
    if existing:
        return existing

    stage = db.query(KanbanStage).filter(KanbanStage.slug == stage_slug).first()
    if not stage:
        raise ValueError(f"Unknown stage: {stage_slug}")

    company_memory = get_or_create_company_memory(db, job.company)
    source_urls = [r.source_url for r in job.source_records if r.source_url]
    item = ApplicationPipelineItem(
        id=uuid.uuid4(),
        canonical_fingerprint=job.canonical_fingerprint,
        canonical_job_id=job.id,
        company_memory_id=company_memory.id,
        kanban_stage_id=stage.id,
        frozen_snapshot=build_frozen_snapshot(job, source_urls),
        application_url_used=job.apply_url,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    append_event(db, item, ApplicationEventType.SAVED, stage_slug=stage_slug)
    return item


def mark_applied(db: Session, item: ApplicationPipelineItem, job: Job | None = None) -> dict:
    snap = item.frozen_snapshot or {}
    source_urls = snap.get("source_urls") or []
    already, existing, reason = check_already_applied(
        db, snap.get("company", ""), snap.get("title", ""), source_urls
    )
    if already and existing and existing.id != item.id:
        return {"warning": True, "reason": reason, "existing_item_id": str(existing.id)}
    append_event(db, item, ApplicationEventType.APPLIED, stage_slug="applied")
    if job:
        item.application_url_used = job.apply_url
    return {"warning": False, "item_id": str(item.id)}
