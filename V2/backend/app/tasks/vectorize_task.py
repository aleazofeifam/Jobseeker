import asyncio
import logging
from app.tasks.celery_app import celery_app
from app.database import async_session_maker
from app.services.embeddings import vectorize_unembedded_jobs

logger = logging.getLogger(__name__)

async def run_vectorization_async():
    async with async_session_maker() as session:
        while True:
            count = await vectorize_unembedded_jobs(session)
            if count == 0:
                break

@celery_app.task
def vectorize_jobs_task():
    """Celery task to run the vectorization in the background."""
    logger.info("Starting background vectorization task")
    asyncio.run(run_vectorization_async())
    return "Vectorization complete"
