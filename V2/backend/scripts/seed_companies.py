import asyncio
import yaml
from pathlib import Path
from app.database import async_session_maker
from app.models.company import TargetCompany
from sqlalchemy.future import select

async def seed_companies():
    yaml_path = Path(__file__).parent.parent / "data" / "target_companies.yaml"
    with open(yaml_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
        companies_data = data.get("companies", [])
    
    # Simple schema parsing (has "slug", "ats", "name")
    # For target_companies_real_2026_06.yaml it has a different format inside "companies" key
    real_path = Path(__file__).parent.parent / "data" / "target_companies_real_2026_06.yaml"
    if real_path.exists():
        with open(real_path, "r", encoding="utf-8") as f:
            real_data = yaml.safe_load(f)
            real_companies = real_data.get("companies", [])
    else:
        real_companies = []

    async with async_session_maker() as session:
        # First pass: seed the basic ones
        for company in companies_data:
            name = company["name"]
            ats = company.get("ats")
            slug = company.get("slug")
            
            stmt = select(TargetCompany).where(TargetCompany.name == name)
            result = await session.execute(stmt)
            existing = result.scalar_one_or_none()
            
            greenhouse_slug = slug if ats == "greenhouse" else None
            lever_slug = slug if ats == "lever" else None
            ashby_slug = slug if ats == "ashby" else None
            
            if not existing:
                new_co = TargetCompany(
                    name=name,
                    industry=company.get("category"),
                    greenhouse_slug=greenhouse_slug,
                    lever_slug=lever_slug,
                    ashby_slug=ashby_slug,
                )
                session.add(new_co)
            else:
                if ats == "greenhouse" and slug: existing.greenhouse_slug = slug
                elif ats == "lever" and slug: existing.lever_slug = slug
                elif ats == "ashby" and slug: existing.ashby_slug = slug
                
        # Second pass: overwrite with verified real data
        for company in real_companies:
            name = company["name"]
            ats = company.get("ats_provider")
            slug = company.get("slug")
            
            stmt = select(TargetCompany).where(TargetCompany.name == name)
            result = await session.execute(stmt)
            existing = result.scalar_one_or_none()
            
            greenhouse_slug = slug if ats == "greenhouse" else None
            lever_slug = slug if ats == "lever" else None
            ashby_slug = slug if ats == "ashby" else None
            
            if not existing:
                new_co = TargetCompany(
                    name=name,
                    greenhouse_slug=greenhouse_slug,
                    lever_slug=lever_slug,
                    ashby_slug=ashby_slug,
                )
                session.add(new_co)
            else:
                if ats == "greenhouse" and slug: existing.greenhouse_slug = slug
                elif ats == "lever" and slug: existing.lever_slug = slug
                elif ats == "ashby" and slug: existing.ashby_slug = slug
                
        await session.commit()
        print("Companies seed complete.")

if __name__ == "__main__":
    asyncio.run(seed_companies())
