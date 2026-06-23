from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List
from pydantic import BaseModel
from app.database import get_db
from app.services.search_orchestrator import SearchOrchestrator

router = APIRouter()

class SearchResponseJob(BaseModel):
    id: str
    title: str
    company: str
    location_raw: Optional[str]
    remote_scope: Optional[str]
    eligibility_flag: Optional[str]
    semantic_score: Optional[float]
    apply_url: Optional[str]
    posted_at: Optional[str]

    class Config:
        from_attributes = True

class SearchResponse(BaseModel):
    results: List[SearchResponseJob]
    total: int
    has_more: bool
    offset: int

@router.get("/", response_model=SearchResponse)
async def search_jobs(
    q: str = Query(..., description="Natural language search query"),
    eligibility_flag: Optional[str] = None,
    remote_scope: Optional[str] = None,
    country_code: Optional[str] = None,
    limit: int = 20,
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
):
    orchestrator = SearchOrchestrator(db)

    filters = {}
    if eligibility_flag: filters["eligibility_flag"] = eligibility_flag
    if remote_scope: filters["remote_scope"] = remote_scope
    if country_code: filters["country_code"] = country_code

    # Fetch limit+1 to detect if there are more results
    results = await orchestrator.search(query=q, filters=filters, limit=limit + 1, offset=offset)

    has_more = len(results) > limit
    page_results = results[:limit]

    out = []
    for job in page_results:
        out.append(SearchResponseJob(
            id=str(job.id),
            title=job.title,
            company=job.company,
            location_raw=job.location_raw,
            remote_scope=job.remote_scope,
            eligibility_flag=job.eligibility_flag,
            semantic_score=job.semantic_score,
            apply_url=job.apply_url,
            posted_at=job.posted_at.isoformat() if job.posted_at else None
        ))

    return SearchResponse(
        results=out,
        total=len(out),
        has_more=has_more,
        offset=offset
    )
