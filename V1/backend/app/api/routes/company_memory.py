import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.schemas import CompanyMemoryUpdate
from app.db.models import CompanyMemory
from app.db.session import get_db
from app.pipeline.crm.company_identity import resolve_company_memory
from app.pipeline.crm.pipeline_service import get_or_create_company_memory
from app.utils.enums import SignalSource

router = APIRouter(prefix="/api/companies", tags=["company-memory"])


@router.get("/memory")
def list_company_memory(db: Session = Depends(get_db)):
    return db.query(CompanyMemory).order_by(CompanyMemory.canonical_company_name.asc()).all()


@router.get("/memory/{name}")
def get_company_memory(name: str, db: Session = Depends(get_db)):
    memory = resolve_company_memory(db, name)
    if not memory:
        raise HTTPException(404, "Company memory not found")
    return memory


@router.post("/memory")
def upsert_company_memory(name: str, payload: CompanyMemoryUpdate, db: Session = Depends(get_db)):
    memory = get_or_create_company_memory(db, name)
    _apply_update(memory, payload)
    db.commit()
    db.refresh(memory)
    return memory


@router.patch("/memory/{memory_id}")
def patch_company_memory(memory_id: uuid.UUID, payload: CompanyMemoryUpdate, db: Session = Depends(get_db)):
    memory = db.get(CompanyMemory, memory_id)
    if not memory:
        raise HTTPException(404, "Company memory not found")
    _apply_update(memory, payload)
    db.commit()
    db.refresh(memory)
    return memory


def _apply_update(memory: CompanyMemory, payload: CompanyMemoryUpdate) -> None:
    if payload.user_company_status is not None:
        memory.user_company_status = payload.user_company_status
    if payload.user_notes is not None:
        memory.user_notes = payload.user_notes
    if payload.aliases is not None:
        memory.aliases = payload.aliases
    # Manual signal overrides mark provenance as user so inference won't clobber them.
    if payload.sponsorship_signal is not None:
        memory.sponsorship_signal = payload.sponsorship_signal
        memory.sponsorship_signal_source = SignalSource.USER
    if payload.remote_from_abroad_signal is not None:
        memory.remote_from_abroad_signal = payload.remote_from_abroad_signal
        memory.remote_from_abroad_signal_source = SignalSource.USER
