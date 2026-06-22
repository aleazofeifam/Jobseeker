import asyncio
from app.database import async_session_maker
from app.models.company import TargetCompany
from sqlalchemy.future import select
import httpx

async def check_greenhouse_slug(slug: str) -> bool:
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs")
        return resp.status_code == 200

async def check_lever_slug(slug: str) -> bool:
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"https://api.lever.co/v0/postings/{slug}?mode=json")
        if resp.status_code == 200: return True
        resp = await client.get(f"https://api.eu.lever.co/v0/postings/{slug}?mode=json")
        return resp.status_code == 200

async def check_ashby_slug(slug: str) -> bool:
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}")
        return resp.status_code == 200

async def validate_slugs():
    async with async_session_maker() as session:
        stmt = select(TargetCompany).where(TargetCompany.slug_status == "unchecked")
        result = await session.execute(stmt)
        companies = result.scalars().all()
        
        print(f"Validating {len(companies)} unchecked companies...")
        for co in companies:
            is_valid = False
            if co.greenhouse_slug:
                is_valid = await check_greenhouse_slug(co.greenhouse_slug)
            elif co.lever_slug:
                is_valid = await check_lever_slug(co.lever_slug)
            elif co.ashby_slug:
                is_valid = await check_ashby_slug(co.ashby_slug)
            else:
                is_valid = True # No slug to check, skip
                
            co.slug_status = "verified" if is_valid else "invalid"
            if not is_valid:
                co.enabled = False
                print(f"[{co.name}] Invalid slug found, disabled.")
            else:
                print(f"[{co.name}] OK")
        
        await session.commit()

if __name__ == "__main__":
    asyncio.run(validate_slugs())
