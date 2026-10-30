"""Deduplicación entre fuentes.

Duplicado si coincide: (a) identificador del ATS, o (b) empresa + título + ubicación
normalizados, o (c) empresa + título normalizados + similitud de descripción.
El registro principal es el del portal oficial de la empresa; recruiter/board
quedan como fuente secundaria.
"""
from __future__ import annotations

from typing import Iterable

from job_search.models import JobPosting, SourceType, Status
from job_search.normalize import normalize_company, normalize_text, normalize_title

_PRIORITY = {
    SourceType.EMPLOYER.value: 0,
    SourceType.RECRUITER.value: 1,
    SourceType.TALENT_NETWORK.value: 2,
    SourceType.JOB_BOARD.value: 3,
}


def _tokens(text: str, limit: int = 1500) -> set[str]:
    return {t for t in normalize_text(text[:limit]).split() if len(t) > 3}


def description_similarity(a: str, b: str) -> float:
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return 0.0
    inter = len(ta & tb)
    union = len(ta | tb)
    return inter / union if union else 0.0


def _loc_key(location_text: str) -> str:
    return normalize_text(location_text)[:60]


def mark_duplicates(jobs: Iterable[JobPosting], similarity_threshold: float = 0.80) -> list[JobPosting]:
    """Marca duplicados in-place (status=rejected + razón) y devuelve la lista."""
    items = list(jobs)

    # 1) agrupación exacta: ats id | empresa+título+ubicación
    groups: dict[str, list[JobPosting]] = {}
    for job in items:
        company = normalize_company(job.employer_name)
        if job.source_job_id:
            key = f"ats::{company}::{job.source_job_id}"
        else:
            key = f"ctl::{company}::{normalize_title(job.title)}::{_loc_key(job.location_text)}"
        groups.setdefault(key, []).append(job)

    # 2) agrupación por similitud de descripción dentro de empresa+título
    by_company_title: dict[str, list[list[JobPosting]]] = {}
    merged_groups: list[list[JobPosting]] = []
    for group in groups.values():
        rep = group[0]
        ct_key = f"{normalize_company(rep.employer_name)}::{normalize_title(rep.title)}"
        placed = False
        for existing in by_company_title.setdefault(ct_key, []):
            if description_similarity(existing[0].description, rep.description) >= similarity_threshold:
                existing.extend(group)
                placed = True
                break
        if not placed:
            by_company_title[ct_key].append(group)
            merged_groups.append(group)

    # 3) elegir principal y marcar el resto
    for group in merged_groups:
        if len(group) < 2:
            continue
        group.sort(key=lambda j: (_PRIORITY.get(str(j.source_type), 9),
                                  -(j.match_score or 0)))
        primary = group[0]
        for dup in group[1:]:
            if dup.status == Status.REJECTED.value:
                continue
            dup.status = Status.REJECTED
            dup.rejection_reason = (
                f"Duplicado de {primary.canonical_url} (fuente principal: {primary.source})"
            )
    return items
