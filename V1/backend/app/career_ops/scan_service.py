"""Scan skill: ensure a company is discovered, validated and crawled in one call.

Wraps the existing target-company discovery/validation and the per-company ATS
crawl so the UI can "scan {company}" and immediately get jobs into the index.
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.db.models import TargetCompany
from app.pipeline.companies.ats_discovery import discover_ats_info
from app.pipeline.companies.validation import validate_company_record
from app.workers.tasks_ingestion import crawl_company_task


def run_scan(
    db: Session,
    *,
    company_id: uuid.UUID | None = None,
    company_name: str | None = None,
    careers_url: str | None = None,
    ats: str | None = None,
    slug: str | None = None,
    sync_crawl: bool = False,
) -> dict:
    company = _resolve_or_create(db, company_id, company_name, careers_url, ats, slug)

    validation = validate_company_record(company, deactivate_on_failure=False)
    db.commit()
    db.refresh(company)

    crawl_result: dict | None = None
    if validation["ok"]:
        if sync_crawl:
            from app.pipeline.ingestion.ats_crawler import crawl_company_board

            try:
                crawl_result = crawl_company_board(db, company.id)
            except ValueError as exc:
                crawl_result = {"error": str(exc)}
        else:
            crawl_company_task.delay(str(company.id))
            crawl_result = {"status": "queued", "company_id": str(company.id)}

    return {
        "company_id": str(company.id),
        "name": company.name,
        "ats": company.ats,
        "slug": company.slug,
        "verified": company.verified,
        "validation": validation,
        "crawl": crawl_result,
    }


def _resolve_or_create(
    db: Session,
    company_id: uuid.UUID | None,
    company_name: str | None,
    careers_url: str | None,
    ats: str | None,
    slug: str | None,
) -> TargetCompany:
    if company_id:
        company = db.get(TargetCompany, company_id)
        if not company:
            raise ValueError("Company not found")
        return company

    if not company_name:
        raise ValueError("company_id o company_name es requerido")

    discovery = discover_ats_info(company_name, careers_url=careers_url, ats=ats, slug=slug)
    if not discovery.get("ats") or not discovery.get("slug"):
        raise ValueError(discovery.get("validation_error") or "No se pudo detectar el ATS de la empresa")

    resolved_ats = discovery["ats"]
    resolved_slug = discovery["slug"].lower()
    existing = (
        db.query(TargetCompany)
        .filter(TargetCompany.ats == resolved_ats, TargetCompany.slug == resolved_slug)
        .first()
    )
    if existing:
        return existing

    company = TargetCompany(
        id=uuid.uuid4(),
        name=company_name.strip(),
        ats=resolved_ats,
        slug=resolved_slug,
        verified=False,
        active=True,
    )
    db.add(company)
    db.flush()
    return company
