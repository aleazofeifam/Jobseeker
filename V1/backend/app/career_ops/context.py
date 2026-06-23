"""Shared helpers for Career Ops skills: load the profile and build job text."""

from __future__ import annotations

import json

from sqlalchemy.orm import Session

from app.db.models import Job, UserProfile


def get_profile(db: Session) -> UserProfile | None:
    return db.query(UserProfile).order_by(UserProfile.created_at.asc()).first()


def profile_summary(profile: UserProfile | None) -> str:
    """Compact text block describing the user, injected into prompts."""
    if not profile:
        return "(El usuario aún no ha configurado su perfil.)"
    structured = profile.structured or {}
    parts: list[str] = []
    if profile.name:
        parts.append(f"Nombre: {profile.name}")
    if profile.archetype:
        parts.append(f"Arquetipo: {profile.archetype}")
    if profile.target_roles:
        parts.append(f"Roles objetivo: {', '.join(profile.target_roles)}")
    if profile.salary_min or profile.salary_target:
        cur = profile.salary_currency or "USD"
        parts.append(f"Salario objetivo: {profile.salary_target or '?'} {cur} (mínimo {profile.salary_min or '?'})")
    if profile.location_prefs:
        parts.append(f"Preferencias de ubicación: {json.dumps(profile.location_prefs, ensure_ascii=False)}")
    # Include the full structured profile so the model has work history, skills, etc.
    parts.append("Perfil estructurado (JSON):")
    parts.append(json.dumps(structured, ensure_ascii=False, indent=2))
    return "\n".join(parts)


def job_to_text(job: Job) -> str:
    """Render a Job row into a job-description-like text block."""
    lines = [
        f"Título: {job.title}",
        f"Empresa: {job.company}",
        f"Ubicación: {job.location_raw or job.city or job.country_code or 'N/D'}",
        f"Modalidad: {job.remote_type} / alcance {job.remote_scope}",
        f"Seniority: {job.seniority}",
        f"Elegibilidad: {job.eligibility_flag} (visa: {job.visa_sponsorship})",
    ]
    if job.salary_min or job.salary_max:
        lines.append(
            f"Salario: {job.salary_min or '?'}-{job.salary_max or '?'} {job.salary_currency or ''}".strip()
        )
    description = job.description_clean or job.description or job.description_summary or ""
    if description:
        lines.append("")
        lines.append("Descripción:")
        lines.append(description[:6000])
    return "\n".join(lines)


def job_short_label(job: Job) -> str:
    return f"{job.title} @ {job.company}"
