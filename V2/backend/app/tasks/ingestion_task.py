import asyncio
import logging
from app.tasks.celery_app import celery_app
from app.database import async_session_maker
from app.services.ingestion_service import IngestionService

logger = logging.getLogger(__name__)

async def run_ingestion_async():
    async with async_session_maker() as session:
        service = IngestionService(session)
        await service.ingest_all_enabled_companies()

@celery_app.task
def ingest_all_ats():
    """Celery task to run the ATS ingestion workflow."""
    logger.info("Starting scheduled ATS ingestion task")
    asyncio.run(run_ingestion_async())
    return "Ingestion complete"

@celery_app.task(name="app.tasks.ingestion_task.ingest_single_company")
def ingest_single_company(company_id: str):
    logger.info(f"Task started: Ingest single company {company_id}")
    async def _run():
        async with async_session_maker() as session:
            from sqlalchemy.future import select
            from app.models.company import TargetCompany
            stmt = select(TargetCompany).where(TargetCompany.id == company_id)
            result = await session.execute(stmt)
            company = result.scalars().first()
            if company:
                service = IngestionService(session)
                await service.ingest_company(company)
                
                # Automatically trigger vectorization after ingestion
                from app.tasks.vectorize_task import process_pending_embeddings
                process_pending_embeddings.delay()
            else:
                logger.error(f"Company {company_id} not found in DB")
    asyncio.run(_run())

@celery_app.task(name="app.tasks.ingestion_task.cleanup_old_jobs")
def cleanup_old_jobs(days: int = 15):
    """Deletes jobs that are older than the specified number of days."""
    logger.info(f"Starting cleanup of jobs older than {days} days")
    async def _run():
        async with async_session_maker() as session:
            from sqlalchemy import delete
            from app.models.job import Job
            from datetime import datetime, timezone, timedelta
            cutoff_date = datetime.now(timezone.utc) - timedelta(days=days)
            stmt = delete(Job).where(Job.posted_at < cutoff_date)
            result = await session.execute(stmt)
            await session.commit()
            logger.info(f"Deleted {result.rowcount} jobs older than {days} days.")
    asyncio.run(_run())
    return "Cleanup complete"
