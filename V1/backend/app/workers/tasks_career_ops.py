"""Async Celery tasks for the slower Career Ops skills.

Results are written to the domain tables (JobEvaluation, TriageResult,
ResumeVersion, CompanyResearchBrief), which the UI polls via the GET endpoints.
"""

import uuid

from app.career_ops import runner
from app.db.session import SessionLocal
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.tasks_career_ops.evaluate_task")
def evaluate_task(job_id: str) -> str:
    db = SessionLocal()
    try:
        evaluation = runner.run_evaluate(db, uuid.UUID(job_id))
        return str(evaluation.id)
    finally:
        db.close()


@celery_app.task(name="app.workers.tasks_career_ops.triage_task")
def triage_task(search_id: str | None = None, job_ids: list[str] | None = None) -> int:
    db = SessionLocal()
    try:
        results = runner.run_triage(
            db,
            search_id=uuid.UUID(search_id) if search_id else None,
            job_ids=[uuid.UUID(j) for j in job_ids] if job_ids else None,
        )
        return len(results)
    finally:
        db.close()


@celery_app.task(name="app.workers.tasks_career_ops.tailor_task")
def tailor_task(job_id: str, base_resume_version_id: str | None = None) -> str:
    db = SessionLocal()
    try:
        version, _ = runner.run_tailor(
            db,
            uuid.UUID(job_id),
            base_resume_version_id=uuid.UUID(base_resume_version_id) if base_resume_version_id else None,
        )
        return str(version.id)
    finally:
        db.close()


@celery_app.task(name="app.workers.tasks_career_ops.research_task")
def research_task(company_name: str | None = None, company_memory_id: str | None = None) -> str:
    db = SessionLocal()
    try:
        brief = runner.run_research(
            db,
            company_name=company_name,
            company_memory_id=uuid.UUID(company_memory_id) if company_memory_id else None,
        )
        return str(brief.id)
    finally:
        db.close()
