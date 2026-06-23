"""Career Ops orchestration: DB + LLM logic shared by API routes and Celery tasks.

Each ``run_*`` function performs one skill end to end (load context, call the
LLM, persist results) so the synchronous endpoints and the async tasks behave
identically.
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.career_ops.context import get_profile, job_short_label, job_to_text, profile_summary
from app.career_ops.skills import (
    apply as apply_skill,
    compare as compare_skill,
    evaluate as evaluate_skill,
    outreach as outreach_skill,
    research as research_skill,
    tailor as tailor_skill,
    triage as triage_skill,
)
from app.db.models import (
    ApplicationPipelineItem,
    CompanyMemory,
    CompanyResearchBrief,
    GeneratedArtifact,
    Job,
    JobEvaluation,
    ResumeVersion,
    Search,
    SearchResult,
    TriageResult,
)
from app.pipeline.crm.company_identity import resolve_company_memory
from app.pipeline.crm.events import append_event
from app.pipeline.crm.pipeline_service import get_or_create_company_memory
from app.utils.enums import ApplicationEventType, ArtifactType


def _require_job(db: Session, job_id: uuid.UUID) -> Job:
    job = db.get(Job, job_id)
    if not job:
        raise ValueError("Job not found")
    return job


# --------------------------------------------------------------------------- evaluate


def run_evaluate(db: Session, job_id: uuid.UUID) -> JobEvaluation:
    job = _require_job(db, job_id)
    profile = get_profile(db)
    result = evaluate_skill.evaluate_job(job_to_text(job), profile_summary(profile))

    evaluation = JobEvaluation(
        id=uuid.uuid4(),
        job_id=job.id,
        score=result["score"],
        grade=result["grade"],
        label=result.get("label"),
        archetype=result.get("archetype"),
        summary=result.get("summary"),
        sections=result.get("sections", {}),
    )
    db.add(evaluation)
    db.commit()
    db.refresh(evaluation)
    return evaluation


def latest_evaluation(db: Session, job_id: uuid.UUID) -> JobEvaluation | None:
    return (
        db.query(JobEvaluation)
        .filter(JobEvaluation.job_id == job_id)
        .order_by(JobEvaluation.created_at.desc())
        .first()
    )


# --------------------------------------------------------------------------- triage


def _jobs_for_triage(db: Session, search_id: uuid.UUID | None, job_ids: list[uuid.UUID] | None) -> list[Job]:
    if job_ids:
        return db.query(Job).filter(Job.id.in_(job_ids)).all()
    if search_id:
        rows = (
            db.query(Job)
            .join(SearchResult, SearchResult.job_id == Job.id)
            .filter(SearchResult.search_id == search_id)
            .order_by(SearchResult.rank_position.asc())
            .all()
        )
        return rows
    return []


def run_triage(
    db: Session,
    *,
    search_id: uuid.UUID | None = None,
    job_ids: list[uuid.UUID] | None = None,
    limit: int = 25,
) -> list[TriageResult]:
    jobs = _jobs_for_triage(db, search_id, job_ids)[:limit]
    if not jobs:
        return []
    profile = get_profile(db)

    blocks = []
    by_id: dict[str, Job] = {}
    for job in jobs:
        by_id[str(job.id)] = job
        loc = job.location_raw or job.country_code or "N/D"
        blocks.append(
            f"[id={job.id}] {job.title} @ {job.company} | {loc} | {job.remote_scope} | "
            f"seniority {job.seniority} | elegibilidad {job.eligibility_flag}"
        )
    jobs_block = "\n".join(blocks)

    parsed = triage_skill.triage_jobs(jobs_block, profile_summary(profile))
    results: list[TriageResult] = []
    for row in parsed.get("results", []):
        job = by_id.get(str(row.get("id")))
        if not job:
            continue
        quick = float(row.get("quick_score", 0) or 0)
        quick = max(0.0, min(5.0, quick))
        tr = TriageResult(
            id=uuid.uuid4(),
            search_id=search_id,
            job_id=job.id,
            quick_score=round(quick, 2),
            dimensions={
                "title_fit": row.get("title_fit"),
                "requirements_fit": row.get("requirements_fit"),
                "logistics_fit": row.get("logistics_fit"),
            },
            recommendation=row.get("recommendation", "maybe"),
            reason=row.get("reason"),
        )
        db.add(tr)
        results.append(tr)
    db.commit()
    for tr in results:
        db.refresh(tr)
    return results


def triage_for_search(db: Session, search_id: uuid.UUID) -> list[TriageResult]:
    return (
        db.query(TriageResult)
        .filter(TriageResult.search_id == search_id)
        .order_by(TriageResult.quick_score.desc())
        .all()
    )


# --------------------------------------------------------------------------- tailor


def run_tailor(
    db: Session,
    job_id: uuid.UUID,
    *,
    base_resume_version_id: uuid.UUID | None = None,
    label: str | None = None,
) -> tuple[ResumeVersion, GeneratedArtifact]:
    job = _require_job(db, job_id)
    profile = get_profile(db)
    base_resume = None
    if base_resume_version_id:
        base = db.get(ResumeVersion, base_resume_version_id)
        base_resume = base.content_md if base else None
    elif profile and profile.raw_resume:
        base_resume = profile.raw_resume

    result = tailor_skill.tailor_resume(job_to_text(job), profile_summary(profile), base_resume)
    content = result.get("content_md", "")
    version_label = label or f"{job.company} - {job.title}"

    version = ResumeVersion(
        id=uuid.uuid4(),
        label=version_label[:256],
        content_md=content,
        is_base=False,
        source_job_id=job.id,
        keywords_matched=result.get("keywords_matched"),
    )
    db.add(version)
    artifact = GeneratedArtifact(
        id=uuid.uuid4(),
        artifact_type=ArtifactType.RESUME,
        job_id=job.id,
        title=version_label[:256],
        content_md=content,
        artifact_metadata={
            "keywords_matched": result.get("keywords_matched"),
            "summary_preview": result.get("summary_preview"),
            "notes": result.get("notes"),
        },
    )
    db.add(artifact)

    # If this job is already tracked, record the resume version used.
    item = (
        db.query(ApplicationPipelineItem)
        .filter(ApplicationPipelineItem.canonical_fingerprint == job.canonical_fingerprint)
        .first()
    )
    if item:
        item.resume_version_used = version_label[:128]
        artifact.pipeline_item_id = item.id

    db.commit()
    db.refresh(version)
    db.refresh(artifact)
    return version, artifact


# --------------------------------------------------------------------------- apply


def run_apply(
    db: Session,
    *,
    job_id: uuid.UUID | None = None,
    pipeline_item_id: uuid.UUID | None = None,
) -> GeneratedArtifact:
    item = None
    if pipeline_item_id:
        item = db.get(ApplicationPipelineItem, pipeline_item_id)
        if not item:
            raise ValueError("Pipeline item not found")
        if item.canonical_job_id:
            job = db.get(Job, item.canonical_job_id)
        else:
            job = None
        job_text = job_to_text(job) if job else _snapshot_to_text(item.frozen_snapshot)
        title = (item.frozen_snapshot or {}).get("title", "puesto")
    else:
        if not job_id:
            raise ValueError("job_id o pipeline_item_id es requerido")
        job = _require_job(db, job_id)
        job_text = job_to_text(job)
        title = job_short_label(job)

    profile = get_profile(db)
    result = apply_skill.apply_assist(job_text, profile_summary(profile))
    content = _apply_result_to_md(result)
    artifact = GeneratedArtifact(
        id=uuid.uuid4(),
        artifact_type=ArtifactType.APPLY_CHECKLIST,
        job_id=job_id if job_id else (job.id if job else None),
        pipeline_item_id=item.id if item else None,
        title=f"Checklist de aplicación - {title}"[:256],
        content_md=content,
        artifact_metadata=result,
    )
    db.add(artifact)
    db.commit()
    db.refresh(artifact)
    return artifact


def _snapshot_to_text(snapshot: dict | None) -> str:
    snapshot = snapshot or {}
    return "\n".join(
        f"{k}: {v}" for k, v in snapshot.items() if isinstance(v, (str, int, float)) and v
    )


def _apply_result_to_md(result: dict) -> str:
    lines: list[str] = []
    if result.get("checklist"):
        lines.append("## Checklist")
        lines += [f"- [ ] {step}" for step in result["checklist"]]
    if result.get("common_answers"):
        lines.append("\n## Respuestas frecuentes")
        for qa in result["common_answers"]:
            lines.append(f"**{qa.get('question', '')}**\n\n{qa.get('answer', '')}\n")
    if result.get("screening_questions"):
        lines.append("\n## Preguntas de screening")
        for qa in result["screening_questions"]:
            lines.append(f"**{qa.get('question', '')}**\n\n{qa.get('answer', '')}\n")
    if result.get("reminders"):
        lines.append("\n## Recordatorios")
        lines += [f"- {r}" for r in result["reminders"]]
    return "\n".join(lines)


# --------------------------------------------------------------------------- research


def run_research(
    db: Session,
    *,
    company_name: str | None = None,
    company_memory_id: uuid.UUID | None = None,
) -> CompanyResearchBrief:
    memory: CompanyMemory | None = None
    if company_memory_id:
        memory = db.get(CompanyMemory, company_memory_id)
        if not memory:
            raise ValueError("Company memory not found")
        name = memory.canonical_company_name
    else:
        if not company_name:
            raise ValueError("company_name o company_memory_id es requerido")
        name = company_name
        memory = resolve_company_memory(db, company_name)

    context = _company_context(db, name, memory)
    result = research_skill.research_company(name, context)

    brief = CompanyResearchBrief(
        id=uuid.uuid4(),
        company_memory_id=memory.id if memory else None,
        company_name=name,
        brief=result,
        sources=["llm"],
    )
    db.add(brief)

    # Surface a short overview into company memory notes for quick reference.
    if memory and result.get("overview"):
        existing = memory.relationship_notes or ""
        stamp = "[research] " + result["overview"][:500]
        if stamp not in existing:
            memory.relationship_notes = (existing + "\n" + stamp).strip()

    db.commit()
    db.refresh(brief)
    return brief


def _company_context(db: Session, name: str, memory: CompanyMemory | None) -> str:
    parts: list[str] = []
    if memory:
        if memory.user_notes:
            parts.append(f"Notas del usuario: {memory.user_notes}")
        parts.append(f"Señal sponsorship: {memory.sponsorship_signal}")
        parts.append(f"Señal remoto desde el extranjero: {memory.remote_from_abroad_signal}")
    sample = db.query(Job).filter(Job.company.ilike(f"%{name}%")).limit(5).all()
    if sample:
        parts.append("Ofertas indexadas recientes:")
        for job in sample:
            parts.append(f"- {job.title} ({job.location_raw or job.country_code or 'N/D'})")
    return "\n".join(parts)


# --------------------------------------------------------------------------- outreach


def run_outreach(
    db: Session,
    *,
    pipeline_item_id: uuid.UUID,
    channel: str = "linkedin_message",
    tone: str = "Professional",
    contact: str | None = None,
    record_event: bool = False,
) -> GeneratedArtifact:
    item = db.get(ApplicationPipelineItem, pipeline_item_id)
    if not item:
        raise ValueError("Pipeline item not found")
    snapshot = item.frozen_snapshot or {}
    company = snapshot.get("company", "la empresa")
    profile = get_profile(db)

    research_context = None
    if item.company_memory_id:
        brief = (
            db.query(CompanyResearchBrief)
            .filter(CompanyResearchBrief.company_memory_id == item.company_memory_id)
            .order_by(CompanyResearchBrief.created_at.desc())
            .first()
        )
        if brief:
            research_context = str(brief.brief)

    result = outreach_skill.draft_outreach(
        company,
        profile_summary(profile),
        channel=channel,
        tone=tone,
        contact=contact,
        research_context=research_context,
    )
    artifact = GeneratedArtifact(
        id=uuid.uuid4(),
        artifact_type=ArtifactType.OUTREACH,
        pipeline_item_id=item.id,
        title=f"Outreach {channel} - {company}"[:256],
        content_md=result.get("message", ""),
        artifact_metadata=result,
    )
    db.add(artifact)
    db.commit()
    db.refresh(artifact)

    if record_event:
        append_event(
            db,
            item,
            ApplicationEventType.RECRUITER_CONTACTED,
            notes=f"Outreach generado ({channel})",
            stage_slug="recruiter-contacted",
        )
    return artifact


# --------------------------------------------------------------------------- compare


def run_compare(
    db: Session,
    *,
    job_ids: list[uuid.UUID] | None = None,
    pipeline_item_ids: list[uuid.UUID] | None = None,
) -> dict:
    jobs: list[Job] = []
    if job_ids:
        jobs = db.query(Job).filter(Job.id.in_(job_ids)).all()
    elif pipeline_item_ids:
        items = db.query(ApplicationPipelineItem).filter(ApplicationPipelineItem.id.in_(pipeline_item_ids)).all()
        ids = [i.canonical_job_id for i in items if i.canonical_job_id]
        jobs = db.query(Job).filter(Job.id.in_(ids)).all()
    if len(jobs) < 2:
        raise ValueError("Se necesitan al menos 2 oportunidades para comparar")

    profile = get_profile(db)
    blocks = []
    for job in jobs:
        evaluation = latest_evaluation(db, job.id)
        eval_line = ""
        if evaluation:
            eval_line = f"\nEvaluación previa: {evaluation.score}/5 ({evaluation.grade}) - {evaluation.summary or ''}"
        blocks.append(f"=== {job_short_label(job)} ===\n{job_to_text(job)}{eval_line}")
    opportunities_block = "\n\n".join(blocks)
    return compare_skill.compare_jobs(opportunities_block, profile_summary(profile))


# --------------------------------------------------------------------------- track


def track_stats(db: Session) -> dict:
    from datetime import datetime, timezone

    from app.db.models import KanbanStage

    stages = db.query(KanbanStage).order_by(KanbanStage.position.asc()).all()
    by_stage = []
    total = 0
    for stage in stages:
        count = (
            db.query(ApplicationPipelineItem)
            .filter(ApplicationPipelineItem.kanban_stage_id == stage.id)
            .count()
        )
        total += count
        by_stage.append({"slug": stage.slug, "name": stage.name, "count": count})

    now = datetime.now(timezone.utc)
    overdue = (
        db.query(ApplicationPipelineItem)
        .filter(
            ApplicationPipelineItem.follow_up_date.isnot(None),
            ApplicationPipelineItem.follow_up_date <= now,
        )
        .count()
    )
    applied = db.query(ApplicationPipelineItem).filter(ApplicationPipelineItem.applied_at.isnot(None)).count()

    def stage_count(slug: str) -> int:
        return next((s["count"] for s in by_stage if s["slug"] == slug), 0)

    responded = stage_count("recruiter-contacted") + stage_count("interviewing") + stage_count("offer")
    response_rate = round(responded / applied, 2) if applied else 0.0

    return {
        "total": total,
        "applied": applied,
        "interviewing": stage_count("interviewing"),
        "offers": stage_count("offer"),
        "overdue_follow_ups": overdue,
        "response_rate": response_rate,
        "by_stage": by_stage,
    }
