from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.database import get_db
from app.models.company import TargetCompany
from app.tasks.ingestion_task import ingest_single_company

router = APIRouter()

class CompanyCreate(BaseModel):
    name: str
    ats_provider: str
    ats_slug: str

@router.post("/")
async def create_company(company_in: CompanyCreate, db: AsyncSession = Depends(get_db)):
    stmt = select(TargetCompany).where(TargetCompany.name == company_in.name)
    result = await db.execute(stmt)
    existing = result.scalars().first()
    
    if existing:
        company = existing
    else:
        company = TargetCompany(name=company_in.name)

    if company_in.ats_provider == "greenhouse":
        company.greenhouse_slug = company_in.ats_slug
    elif company_in.ats_provider == "lever":
        company.lever_slug = company_in.ats_slug
    elif company_in.ats_provider == "ashby":
        company.ashby_slug = company_in.ats_slug
    elif company_in.ats_provider == "official_careers_page":
        company.official_careers_url = company_in.ats_slug
    else:
        raise HTTPException(status_code=400, detail="Unsupported ATS Provider")

    if not existing:
        db.add(company)
        
    await db.commit()
    await db.refresh(company)
    
    # Enqueue celery task for immediate ingestion
    ingest_single_company.delay(str(company.id))

    return {"status": "success", "id": str(company.id), "message": "Empresa guardada/actualizada, la extracción se está realizando en background."}
