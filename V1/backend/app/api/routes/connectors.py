import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.connectors.registry import get_connectors
from app.db.models import IngestionRun, Job, TargetCompany
from app.db.session import get_db
from app.pipeline.companies.ats_discovery import discover_ats_info
from app.pipeline.companies.validation import validate_all, validate_company_record
from app.pipeline.ingestion.ats_crawler import crawl_company_board
from app.workers.tasks_ingestion import crawl_ats_task

router = APIRouter(prefix="/api", tags=["system"])


class TargetCompanyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    ats: str
    slug: str
    category: str | None = None
    stage: str | None = None
    region: str | None = None
    hires_sales: bool = False
    verified: bool = False
    active: bool = True
    ats_confidence: str | None = None
    notes: str | None = None
    last_validated_at: datetime | None = None
    validation_error: str | None = None
    job_count_last_seen: int = 0


class TargetCompanyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=256)
    careers_url: str | None = None
    ats: str | None = None
    slug: str | None = None
    category: str | None = None
    hires_sales: bool = False
    notes: str | None = None
    auto_crawl: bool = True


class TargetCompanyUpdate(BaseModel):
    name: str | None = None
    careers_url: str | None = None
    ats: str | None = None
    slug: str | None = None
    category: str | None = None
    hires_sales: bool | None = None
    active: bool | None = None
    notes: str | None = None


class TargetCompanyDiscover(BaseModel):
    name: str = Field(min_length=1, max_length=256)
    careers_url: str | None = None
    ats: str | None = None
    slug: str | None = None


class TargetCompanyCreateResponse(BaseModel):
    company: TargetCompanyOut
    validation: dict
    crawl: dict | None = None


@router.get("/connectors/health")
def connectors_health(db: Session = Depends(get_db)):
    connectors = get_connectors()
    return {
        "connectors": [c.health_check() for c in connectors.values()],
        "last_ingestion": db.query(IngestionRun).order_by(IngestionRun.started_at.desc()).first(),
        "index_job_count": db.query(Job).filter(Job.is_stale.is_(False)).count(),
    }


@router.post("/ingestion/trigger")
def trigger_ingestion(ats: str | None = None, db: Session = Depends(get_db)):
    crawl_ats_task.delay(ats)
    return {"status": "queued", "ats": ats}


@router.get("/ingestion/status")
def ingestion_status(db: Session = Depends(get_db)):
    run = db.query(IngestionRun).order_by(IngestionRun.started_at.desc()).first()
    if not run:
        return {"status": "never_run"}
    return {
        "id": str(run.id),
        "status": run.status,
        "companies_processed": run.companies_processed,
        "jobs_ingested": run.jobs_ingested,
        "errors": run.errors,
        "started_at": run.started_at,
        "finished_at": run.finished_at,
    }


def _find_duplicate(db: Session, ats: str, slug: str, exclude_id: uuid.UUID | None = None) -> TargetCompany | None:
    query = db.query(TargetCompany).filter(TargetCompany.ats == ats, TargetCompany.slug == slug.lower())
    if exclude_id:
        query = query.filter(TargetCompany.id != exclude_id)
    return query.first()


@router.get("/target-companies", response_model=list[TargetCompanyOut])
def list_companies(
    db: Session = Depends(get_db),
    active_only: bool = False,
    verified_only: bool = False,
):
    q = db.query(TargetCompany)
    if active_only:
        q = q.filter(TargetCompany.active.is_(True))
    if verified_only:
        q = q.filter(TargetCompany.verified.is_(True))
    return q.order_by(TargetCompany.name.asc()).all()


@router.get("/target-companies/{company_id}", response_model=TargetCompanyOut)
def get_company(company_id: uuid.UUID, db: Session = Depends(get_db)):
    company = db.query(TargetCompany).filter(TargetCompany.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    return company


@router.post("/target-companies/discover")
def discover_company(payload: TargetCompanyDiscover):
    return discover_ats_info(
        payload.name,
        careers_url=payload.careers_url,
        ats=payload.ats,
        slug=payload.slug,
    )


@router.post("/target-companies", response_model=TargetCompanyCreateResponse)
def add_company(payload: TargetCompanyCreate, db: Session = Depends(get_db)):
    discovery = discover_ats_info(
        payload.name,
        careers_url=payload.careers_url,
        ats=payload.ats,
        slug=payload.slug,
    )
    if not discovery.get("ats") or not discovery.get("slug"):
        raise HTTPException(status_code=400, detail=discovery.get("validation_error") or "Could not resolve ATS info")

    ats = discovery["ats"]
    slug = discovery["slug"].lower()
    duplicate = _find_duplicate(db, ats, slug)
    if duplicate:
        raise HTTPException(
            status_code=409,
            detail=f"Company already exists: {duplicate.name} ({duplicate.ats}/{duplicate.slug})",
        )

    company = TargetCompany(
        id=uuid.uuid4(),
        name=payload.name.strip(),
        ats=ats,
        slug=slug,
        category=payload.category,
        hires_sales=payload.hires_sales,
        notes=payload.notes,
        verified=False,
        active=True,
    )
    db.add(company)
    db.flush()

    validation = validate_company_record(company, deactivate_on_failure=False)
    db.commit()
    db.refresh(company)

    crawl_result = None
    if payload.auto_crawl and validation["ok"]:
        try:
            crawl_result = crawl_company_board(db, company.id)
        except ValueError as exc:
            crawl_result = {"error": str(exc)}

    return TargetCompanyCreateResponse(company=company, validation=validation, crawl=crawl_result)


@router.patch("/target-companies/{company_id}", response_model=TargetCompanyCreateResponse)
def update_company(company_id: uuid.UUID, payload: TargetCompanyUpdate, db: Session = Depends(get_db)):
    company = db.query(TargetCompany).filter(TargetCompany.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    if payload.name is not None:
        company.name = payload.name.strip()
    if payload.category is not None:
        company.category = payload.category
    if payload.hires_sales is not None:
        company.hires_sales = payload.hires_sales
    if payload.active is not None:
        company.active = payload.active
    if payload.notes is not None:
        company.notes = payload.notes

    rediscover = payload.careers_url is not None or payload.ats is not None or payload.slug is not None
    if rediscover:
        discovery = discover_ats_info(
            company.name,
            careers_url=payload.careers_url,
            ats=payload.ats or company.ats,
            slug=payload.slug or company.slug,
        )
        if not discovery.get("ats") or not discovery.get("slug"):
            raise HTTPException(status_code=400, detail=discovery.get("validation_error") or "Could not resolve ATS info")
        duplicate = _find_duplicate(db, discovery["ats"], discovery["slug"].lower(), exclude_id=company.id)
        if duplicate:
            raise HTTPException(status_code=409, detail=f"Another company already uses {discovery['ats']}/{discovery['slug']}")
        company.ats = discovery["ats"]
        company.slug = discovery["slug"].lower()

    validation = validate_company_record(company, deactivate_on_failure=False)
    db.commit()
    db.refresh(company)
    return TargetCompanyCreateResponse(company=company, validation=validation)


@router.delete("/target-companies/{company_id}")
def delete_company(company_id: uuid.UUID, db: Session = Depends(get_db)):
    company = db.query(TargetCompany).filter(TargetCompany.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    company.active = False
    db.commit()
    return {"status": "deactivated", "id": str(company.id)}


@router.post("/target-companies/{company_id}/validate")
def validate_one_company(company_id: uuid.UUID, db: Session = Depends(get_db)):
    company = db.query(TargetCompany).filter(TargetCompany.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    result = validate_company_record(company, deactivate_on_failure=False)
    db.commit()
    db.refresh(company)
    return {"company": TargetCompanyOut.model_validate(company), "validation": result}


@router.post("/target-companies/{company_id}/crawl")
def crawl_one_company(company_id: uuid.UUID, db: Session = Depends(get_db)):
    try:
        return crawl_company_board(db, company_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/target-companies/validate")
def validate_companies(
    db: Session = Depends(get_db),
    limit: int | None = Query(default=None, ge=1),
):
    return validate_all(db, limit=limit, deactivate_on_failure=True)
