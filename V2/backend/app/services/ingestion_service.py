import asyncio
import logging
from sqlalchemy.future import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.database import async_session_maker
from app.models.company import TargetCompany
from app.models.job import Job, JobSourceRecord
from app.models.raw_record import RawJobRecord
from app.connectors.registry import connector_registry
from app.services.fingerprint import compute_canonical_fingerprint
from app.services.normalizer import normalize_title, compute_duplicate_group_id
from app.services.inference import infer_eligibility, infer_remote_scope, infer_language

logger = logging.getLogger(__name__)

class IngestionService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def ingest_all_enabled_companies(self):
        """Iterates over all enabled TargetCompanies and runs their primary ATS connector."""
        stmt = select(TargetCompany).where(TargetCompany.enabled == True)
        result = await self.session.execute(stmt)
        companies = result.scalars().all()
        
        logger.info(f"Starting ingestion for {len(companies)} enabled companies")
        for company in companies:
            try:
                await self.ingest_company(company)
            except Exception as e:
                logger.error(f"Failed to ingest company {company.name}: {str(e)}")

    async def ingest_company(self, company: TargetCompany):
        """Determine primary ATS and fetch jobs."""
        ats_provider = None
        slug = None
        
        if company.greenhouse_slug:
            ats_provider = "greenhouse"
            slug = company.greenhouse_slug
        elif company.lever_slug:
            ats_provider = "lever"
            slug = company.lever_slug
        elif company.official_careers_url:
            ats_provider = "official_careers_page"
            slug = company.official_careers_url
        elif company.name and not (company.greenhouse_slug or company.lever_slug or company.ashby_slug):
            # Fallback for companies with no ATS assigned but we want to try to scrape their official site
            ats_provider = "official_careers_page"
            slug = company.name
            
        if not ats_provider or not slug:
            logger.warning(f"Skipping {company.name}: No ATS slug/url configured.")
            return

        if ats_provider == "official_careers_page":
            from app.connectors.advanced_scraper import AdvancedScraperConnector
            connector = AdvancedScraperConnector()
            if not slug.startswith("http"):
                logger.warning(f"official_careers_page requires a full URL. '{slug}' is invalid.")
                return
        else:
            connector = connector_registry.get_connector(ats_provider)

        if not connector:
            logger.warning(f"Skipping {company.name}: Connector '{ats_provider}' not found.")
            return

        logger.info(f"Ingesting {company.name} via {ats_provider} ({slug})")
        
        count = 0
        async for raw_payload in connector.fetch_jobs_for_company(slug):
            # Save Raw Record
            raw_rec = RawJobRecord(source=ats_provider, raw_payload=raw_payload)
            self.session.add(raw_rec)
            
            # Map to Job
            job = connector.map_to_job(raw_payload, company.name, slug)
            
            # Normalization
            job.normalized_title = normalize_title(job.title)
            job.normalized_company = job.company.strip().lower()
            
            # Inference
            job.eligibility_flag = infer_eligibility(job.description_clean, job.location_raw)
            job.remote_scope = infer_remote_scope(job.description_clean, job.location_raw)
            job.language = infer_language(job.description_clean)
            
            # Deduplication ID
            job.duplicate_group_id = compute_duplicate_group_id(
                normalized_company=job.normalized_company,
                normalized_title=job.normalized_title,
                country_code=job.country_code or "unknown"
            )
            
            # Compute canonical fingerprint
            job.canonical_fingerprint = compute_canonical_fingerprint(
                normalized_company=job.normalized_company,
                normalized_title=job.normalized_title,
                country_code=job.country_code or "UNKNOWN",
                city=job.city or "UNKNOWN"
            )
            
            # Unique ID for DB constraints across sources
            job.canonical_id = f"{job.canonical_fingerprint}_{ats_provider}_{job.source_job_id}"
            
            # Upsert Logic: Does this exact job ID from this source exist?
            stmt = select(Job).where(Job.canonical_id == job.canonical_id)
            existing = (await self.session.execute(stmt)).scalar_one_or_none()
            
            if existing:
                # Update expiration, last seen
                existing.expires_at = None 
                existing.raw_payload = job.raw_payload
                # Update source record
                stmt_sr = select(JobSourceRecord).where(
                    JobSourceRecord.job_id == existing.id, 
                    JobSourceRecord.source == ats_provider
                )
                sr = (await self.session.execute(stmt_sr)).scalar_one_or_none()
                if sr:
                    from datetime import datetime, timezone
                    sr.last_seen_at = datetime.now(timezone.utc)
            else:
                # Insert
                self.session.add(job)
                await self.session.flush() # get job.id
                
                # Add Source Record
                sr = JobSourceRecord(
                    job_id=job.id,
                    source=ats_provider,
                    source_url=job.source_url,
                    source_job_id=job.source_job_id,
                    raw_metadata=raw_payload
                )
                self.session.add(sr)
                
            count += 1
            
        await self.session.commit()
        logger.info(f"Ingested {count} jobs for {company.name}.")
