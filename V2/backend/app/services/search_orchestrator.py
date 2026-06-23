import logging
from sqlalchemy.future import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import or_, and_, desc
from app.models.job import Job, JobEmbedding
from app.services.embeddings import get_embedding_model
from app.services.query_expansion import expand_query

logger = logging.getLogger(__name__)

class SearchOrchestrator:
    def __init__(self, session: AsyncSession):
        self.session = session
        
    async def search(self, query: str, filters: dict = None, limit: int = 20, offset: int = 0):
        """
        Executes a semantic search over jobs combined with hard filters.
        """
        model = get_embedding_model()
        query_vector = model.encode(query).tolist()
        
        # Base query joining embeddings
        stmt = (
            select(Job, JobEmbedding.vector.cosine_distance(query_vector).label("distance"))
            .join(JobEmbedding, Job.id == JobEmbedding.job_id)
        )
        
        # Apply filters (eligibility, remote_scope, etc.)
        if filters:
            if filters.get("eligibility_flag"):
                stmt = stmt.where(Job.eligibility_flag == filters["eligibility_flag"])
            if filters.get("remote_scope"):
                stmt = stmt.where(Job.remote_scope == filters["remote_scope"])
            if filters.get("country_code"):
                stmt = stmt.where(Job.country_code == filters["country_code"])
            if filters.get("source"):
                stmt = stmt.where(Job.source == filters["source"])
                
        # Order by closest vector (lowest distance) and secondary freshness
        stmt = stmt.order_by(JobEmbedding.vector.cosine_distance(query_vector), desc(Job.posted_at))
        stmt = stmt.offset(offset).limit(limit)
        
        result = await self.session.execute(stmt)
        rows = result.all()
        
        # Format results
        results = []
        for row in rows:
            job = row.Job
            distance = row.distance
            job.semantic_score = 1.0 - float(distance) # basic score
            results.append(job)
            
        return results
