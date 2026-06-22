from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import List, Optional
from pydantic import BaseModel
from app.database import get_db
from app.models.job import Job

router = APIRouter()

class JobDetail(BaseModel):
    id: str
    title: str
    company: str
    description_clean: Optional[str]
    apply_url: Optional[str]
    source: str
    
    class Config:
        from_attributes = True

@router.get("/{job_id}", response_model=JobDetail)
async def get_job(job_id: str, db: AsyncSession = Depends(get_db)):
    stmt = select(Job).where(Job.id == job_id)
    result = await db.execute(stmt)
    job = result.scalar_one_or_none()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
        
    return JobDetail(
        id=str(job.id),
        title=job.title,
        company=job.company,
        description_clean=job.description_clean,
        apply_url=job.apply_url,
        source=job.source
    )
