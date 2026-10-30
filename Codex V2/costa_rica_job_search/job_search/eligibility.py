from __future__ import annotations

from .config import AppConfig
from .models import Eligibility, JobPosting, JobStatus, WorkplaceType
from .text import fold_text


def classify_eligibility(job: JobPosting, config: AppConfig) -> JobPosting:
    location = fold_text(job.location_text)
    text = fold_text(f"{job.location_text or ''} {job.description or ''} {job.requirements or ''}")

    for phrase in config.search.rejected_location_phrases:
        if fold_text(phrase) in text:
            job.costa_rica_eligible = Eligibility.NO
            job.eligibility_reason = f"Restricción explícita detectada: {phrase}"
            job.rejection_reason = job.eligibility_reason
            job.status = JobStatus.REJECTED
            return job

    if any(term in text for term in ["relocation required", "must relocate", "requiere reubicacion"]):
        if "costa rica" not in text:
            job.costa_rica_eligible = Eligibility.NO
            job.eligibility_reason = "Requiere reubicación fuera de Costa Rica"
            job.rejection_reason = job.eligibility_reason
            job.status = JobStatus.REJECTED
            return job

    cr_terms = [
        "costa rica",
        "tres rios",
        "la union",
        "curridabat",
        "san jose",
        "cartago",
        "heredia",
        "escazu",
        "santa ana",
    ]
    if any(term in text for term in cr_terms):
        job.costa_rica_eligible = Eligibility.YES
        job.eligibility_reason = "La publicación menciona Costa Rica o una ubicación local aceptada"
        job.status = JobStatus.ACTIVE
        return job

    accepted_regions = [fold_text(item) for item in config.search.accepted_remote_regions]
    region_match = next((item for item in accepted_regions if item in text), None)
    if job.workplace_type == WorkplaceType.REMOTE and region_match:
        if region_match in {"latam", "latin america", "americas", "worldwide", "global remote", "international remote"}:
            job.costa_rica_eligible = Eligibility.REVIEW
            job.eligibility_reason = f"Remoto regional ({region_match}) sin lista inequívoca de países"
            job.remote_region = region_match
            job.status = JobStatus.REVIEW
        else:
            job.costa_rica_eligible = Eligibility.YES
            job.eligibility_reason = f"Remoto compatible: {region_match}"
            job.remote_region = region_match
            job.status = JobStatus.ACTIVE
        return job

    if job.workplace_type == WorkplaceType.REMOTE:
        job.costa_rica_eligible = Eligibility.REVIEW
        job.eligibility_reason = "El puesto es remoto, pero no publica una región de contratación verificable"
        job.status = JobStatus.REVIEW
        return job

    if any(term in location for term in ["americas", "latam", "latin america"]):
        job.costa_rica_eligible = Eligibility.REVIEW
        job.eligibility_reason = "La ubicación regional requiere confirmación manual"
        job.status = JobStatus.REVIEW
        return job

    if not location:
        job.costa_rica_eligible = Eligibility.REVIEW
        job.eligibility_reason = "Ubicación no publicada"
        job.status = JobStatus.REVIEW
        return job

    job.costa_rica_eligible = Eligibility.NO
    job.eligibility_reason = "La ubicación publicada no demuestra compatibilidad con residencia en Costa Rica"
    job.rejection_reason = job.eligibility_reason
    job.status = JobStatus.REJECTED
    return job
