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
        raise HTTPException(status_code=400, detail="Company already exists.")

    new_company = TargetCompany(name=company_in.name)
    if company_in.ats_provider == "greenhouse":
        new_company.greenhouse_slug = company_in.ats_slug
    elif company_in.ats_provider == "lever":
        new_company.lever_slug = company_in.ats_slug
    elif company_in.ats_provider == "ashby":
        new_company.ashby_slug = company_in.ats_slug
    else:
        raise HTTPException(status_code=400, detail="Unsupported ATS Provider")

    db.add(new_company)
    await db.commit()
    await db.refresh(new_company)
    
    # Enqueue celery task for immediate ingestion
    ingest_single_company.delay(str(new_company.id))

    return {"status": "success", "id": str(new_company.id), "message": "Empresa guardada, la extracción se está realizando en background."}
