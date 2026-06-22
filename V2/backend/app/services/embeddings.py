import logging
from sqlalchemy.future import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.job import Job, JobEmbedding
from app.config import settings
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)

# Load model lazily
_model = None

def get_embedding_model():
    global _model
    if _model is None:
        logger.info(f"Loading SentenceTransformer model: {settings.EMBEDDING_MODEL}")
        _model = SentenceTransformer(settings.EMBEDDING_MODEL)
    return _model

async def vectorize_unembedded_jobs(session: AsyncSession):
    """Finds jobs without embeddings and generates them."""
    # Find jobs that do not have an embedding
    stmt = select(Job).outerjoin(JobEmbedding).where(JobEmbedding.id == None).limit(100)
    result = await session.execute(stmt)
    jobs = result.scalars().all()
    
    if not jobs:
        return 0
        
    logger.info(f"Vectorizing {len(jobs)} jobs...")
    model = get_embedding_model()
    
    for job in jobs:
        text_to_embed = f"{job.title} at {job.company}. {job.description_summary or job.description_clean}"
        # Max tokens handling internally by sentence-transformers, but let's truncate characters just in case
        text_to_embed = text_to_embed[:8000]
        
        vector = model.encode(text_to_embed).tolist()
        
        embedding = JobEmbedding(
            job_id=job.id,
            model=settings.EMBEDDING_MODEL,
            vector=vector
        )
        session.add(embedding)
        
    await session.commit()
    return len(jobs)
