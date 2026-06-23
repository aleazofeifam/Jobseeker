import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.career_ops.skills import profile as profile_skill
from app.db.models import UserProfile
from app.db.session import get_db
from app.llm import openrouter_client

router = APIRouter(prefix="/api/profile", tags=["career-ops"])


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str | None = None
    raw_resume: str | None = None
    structured: dict = {}
    target_roles: list = []
    archetype: str | None = None
    location_prefs: dict = {}
    salary_min: float | None = None
    salary_target: float | None = None
    salary_currency: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class ProfileSetup(BaseModel):
    raw_resume: str
    name: str | None = None
    extra_context: str | None = None


class ProfileUpdate(BaseModel):
    name: str | None = None
    archetype: str | None = None
    target_roles: list[str] | None = None
    location_prefs: dict | None = None
    salary_min: float | None = None
    salary_target: float | None = None
    salary_currency: str | None = None
    structured: dict | None = None


def _get_singleton(db: Session) -> UserProfile | None:
    return db.query(UserProfile).order_by(UserProfile.created_at.asc()).first()


@router.get("", response_model=ProfileOut | None)
def get_profile(db: Session = Depends(get_db)):
    return _get_singleton(db)


@router.post("", response_model=ProfileOut)
def setup_profile(payload: ProfileSetup, db: Session = Depends(get_db)):
    if not openrouter_client.is_configured():
        raise HTTPException(status_code=400, detail="OPENROUTER_API_KEY no configurada; no se puede parsear el CV.")
    parsed = profile_skill.parse_resume(payload.raw_resume, extra_context=payload.extra_context)
    structured = parsed.get("structured", {})
    target = structured.get("target", {}) if isinstance(structured, dict) else {}
    comp = structured.get("compensation", {}) if isinstance(structured, dict) else {}

    profile = _get_singleton(db)
    if not profile:
        profile = UserProfile(id=uuid.uuid4())
        db.add(profile)

    profile.raw_resume = payload.raw_resume
    profile.structured = structured
    profile.name = payload.name or parsed.get("name") or structured.get("name")
    profile.archetype = parsed.get("archetype")
    roles = parsed.get("target_roles") or []
    if not roles and target:
        primary = target.get("primary_role")
        roles = ([primary] if primary else []) + (target.get("secondary_roles") or [])
    profile.target_roles = roles
    profile.location_prefs = {
        "location": structured.get("location"),
        "work_preference": structured.get("work_preference"),
        "visa_status": structured.get("visa_status"),
    }
    profile.salary_min = _money(comp.get("minimum"))
    profile.salary_target = _money(comp.get("target"))
    profile.salary_currency = comp.get("currency")

    db.commit()
    db.refresh(profile)
    return profile


@router.patch("", response_model=ProfileOut)
def update_profile(payload: ProfileUpdate, db: Session = Depends(get_db)):
    profile = _get_singleton(db)
    if not profile:
        raise HTTPException(status_code=404, detail="Perfil no encontrado. Crea uno primero con POST /api/profile.")
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(profile, key, value)
    db.commit()
    db.refresh(profile)
    return profile


def _money(value) -> float | None:  # noqa: ANN001
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    digits = "".join(ch for ch in str(value) if ch.isdigit() or ch == ".")
    try:
        return float(digits) if digits else None
    except ValueError:
        return None
