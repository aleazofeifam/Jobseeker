import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.career_ops import runner
from app.career_ops.scan_service import run_scan
from app.db.models import GeneratedArtifact, JobEvaluation, ResumeVersion, TriageResult
from app.db.session import get_db
from app.llm import openrouter_client
from app.workers.tasks_career_ops import evaluate_task, research_task, tailor_task, triage_task

router = APIRouter(prefix="/api/career-ops", tags=["career-ops"])


def _require_llm() -> None:
    if not openrouter_client.is_configured():
        raise HTTPException(
            status_code=400,
            detail="OPENROUTER_API_KEY no configurada. Añádela en .env para usar las skills de Career Ops.",
        )


# --------------------------------------------------------------------------- schemas


class EvaluationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    job_id: uuid.UUID
    score: float
    grade: str
    label: str | None = None
    archetype: str | None = None
    summary: str | None = None
    sections: dict = {}
    created_at: datetime | None = None


class TriageResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    job_id: uuid.UUID
    search_id: uuid.UUID | None = None
    quick_score: float
    dimensions: dict = {}
    recommendation: str
    reason: str | None = None
    created_at: datetime | None = None


class ArtifactOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    artifact_type: str
    job_id: uuid.UUID | None = None
    pipeline_item_id: uuid.UUID | None = None
    title: str | None = None
    content_md: str
    artifact_metadata: dict = {}
    created_at: datetime | None = None


class ResumeVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    label: str
    content_md: str
    is_base: bool
    source_job_id: uuid.UUID | None = None
    keywords_matched: list | None = None
    created_at: datetime | None = None


class ScanRequest(BaseModel):
    company_id: uuid.UUID | None = None
    company_name: str | None = None
    careers_url: str | None = None
    ats: str | None = None
    slug: str | None = None


class JobRequest(BaseModel):
    job_id: uuid.UUID
    async_mode: bool = False


class TriageRequest(BaseModel):
    search_id: uuid.UUID | None = None
    job_ids: list[uuid.UUID] | None = None
    limit: int = 25
    async_mode: bool = False


class TailorRequest(BaseModel):
    job_id: uuid.UUID
    base_resume_version_id: uuid.UUID | None = None
    label: str | None = None
    async_mode: bool = False


class ApplyRequest(BaseModel):
    job_id: uuid.UUID | None = None
    pipeline_item_id: uuid.UUID | None = None


class ResearchRequest(BaseModel):
    company_name: str | None = None
    company_memory_id: uuid.UUID | None = None
    async_mode: bool = False


class OutreachRequest(BaseModel):
    pipeline_item_id: uuid.UUID
    channel: str = "linkedin_message"
    tone: str = "Professional"
    contact: str | None = None
    record_event: bool = False


class CompareRequest(BaseModel):
    job_ids: list[uuid.UUID] | None = None
    pipeline_item_ids: list[uuid.UUID] | None = None


# --------------------------------------------------------------------------- scan


@router.post("/scan")
def scan(payload: ScanRequest, db: Session = Depends(get_db)):
    try:
        return run_scan(
            db,
            company_id=payload.company_id,
            company_name=payload.company_name,
            careers_url=payload.careers_url,
            ats=payload.ats,
            slug=payload.slug,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# --------------------------------------------------------------------------- evaluate


@router.post("/evaluate")
def evaluate(payload: JobRequest, db: Session = Depends(get_db)):
    _require_llm()
    if payload.async_mode:
        evaluate_task.delay(str(payload.job_id))
        return {"status": "queued", "job_id": str(payload.job_id)}
    try:
        evaluation = runner.run_evaluate(db, payload.job_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return EvaluationOut.model_validate(evaluation)


@router.get("/evaluations/{job_id}", response_model=EvaluationOut | None)
def get_evaluation(job_id: uuid.UUID, db: Session = Depends(get_db)):
    return runner.latest_evaluation(db, job_id)


# --------------------------------------------------------------------------- triage


@router.post("/triage")
def triage(payload: TriageRequest, db: Session = Depends(get_db)):
    _require_llm()
    if not payload.search_id and not payload.job_ids:
        raise HTTPException(status_code=400, detail="search_id o job_ids es requerido")
    if payload.async_mode:
        triage_task.delay(
            str(payload.search_id) if payload.search_id else None,
            [str(j) for j in payload.job_ids] if payload.job_ids else None,
        )
        return {"status": "queued"}
    results = runner.run_triage(
        db, search_id=payload.search_id, job_ids=payload.job_ids, limit=payload.limit
    )
    return [TriageResultOut.model_validate(r) for r in results]


@router.get("/triage", response_model=list[TriageResultOut])
def get_triage(search_id: uuid.UUID, db: Session = Depends(get_db)):
    return runner.triage_for_search(db, search_id)


# --------------------------------------------------------------------------- tailor


@router.post("/tailor-resume")
def tailor_resume(payload: TailorRequest, db: Session = Depends(get_db)):
    _require_llm()
    if payload.async_mode:
        tailor_task.delay(
            str(payload.job_id),
            str(payload.base_resume_version_id) if payload.base_resume_version_id else None,
        )
        return {"status": "queued", "job_id": str(payload.job_id)}
    try:
        version, artifact = runner.run_tailor(
            db, payload.job_id, base_resume_version_id=payload.base_resume_version_id, label=payload.label
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "resume_version": ResumeVersionOut.model_validate(version),
        "artifact": ArtifactOut.model_validate(artifact),
    }


@router.get("/resume-versions", response_model=list[ResumeVersionOut])
def list_resume_versions(db: Session = Depends(get_db), job_id: uuid.UUID | None = None):
    q = db.query(ResumeVersion)
    if job_id:
        q = q.filter(ResumeVersion.source_job_id == job_id)
    return q.order_by(ResumeVersion.created_at.desc()).all()


# --------------------------------------------------------------------------- apply


@router.post("/apply-assist", response_model=ArtifactOut)
def apply_assist(payload: ApplyRequest, db: Session = Depends(get_db)):
    _require_llm()
    try:
        artifact = runner.run_apply(db, job_id=payload.job_id, pipeline_item_id=payload.pipeline_item_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return artifact


# --------------------------------------------------------------------------- research


@router.post("/research")
def research(payload: ResearchRequest, db: Session = Depends(get_db)):
    _require_llm()
    if not payload.company_name and not payload.company_memory_id:
        raise HTTPException(status_code=400, detail="company_name o company_memory_id es requerido")
    if payload.async_mode:
        research_task.delay(
            payload.company_name,
            str(payload.company_memory_id) if payload.company_memory_id else None,
        )
        return {"status": "queued"}
    try:
        brief = runner.run_research(
            db, company_name=payload.company_name, company_memory_id=payload.company_memory_id
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "id": str(brief.id),
        "company_name": brief.company_name,
        "brief": brief.brief,
        "created_at": brief.created_at,
    }


# --------------------------------------------------------------------------- outreach


@router.post("/outreach", response_model=ArtifactOut)
def outreach(payload: OutreachRequest, db: Session = Depends(get_db)):
    _require_llm()
    try:
        artifact = runner.run_outreach(
            db,
            pipeline_item_id=payload.pipeline_item_id,
            channel=payload.channel,
            tone=payload.tone,
            contact=payload.contact,
            record_event=payload.record_event,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return artifact


# --------------------------------------------------------------------------- compare


@router.post("/compare")
def compare(payload: CompareRequest, db: Session = Depends(get_db)):
    _require_llm()
    try:
        return runner.run_compare(db, job_ids=payload.job_ids, pipeline_item_ids=payload.pipeline_item_ids)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# --------------------------------------------------------------------------- artifacts + track


@router.get("/artifacts", response_model=list[ArtifactOut])
def list_artifacts(
    db: Session = Depends(get_db),
    pipeline_item_id: uuid.UUID | None = None,
    job_id: uuid.UUID | None = None,
    artifact_type: str | None = None,
):
    q = db.query(GeneratedArtifact)
    if pipeline_item_id:
        q = q.filter(GeneratedArtifact.pipeline_item_id == pipeline_item_id)
    if job_id:
        q = q.filter(GeneratedArtifact.job_id == job_id)
    if artifact_type:
        q = q.filter(GeneratedArtifact.artifact_type == artifact_type)
    return q.order_by(GeneratedArtifact.created_at.desc()).all()


@router.get("/track/stats")
def track(db: Session = Depends(get_db)):
    return runner.track_stats(db)


@router.get("/status")
def status():
    return {"llm_configured": openrouter_client.is_configured()}
