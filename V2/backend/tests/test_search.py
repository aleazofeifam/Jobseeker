import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app

@pytest.mark.asyncio
async def test_search_endpoint_real_results():
    """
    Tests the search API by doing a semantic search for 'Account Executive'.
    Ensures that real results are returned from the database.
    """
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/search/?q=Account%20Executive&limit=5")
        assert response.status_code == 200
        
        results = response.json()
        assert isinstance(results, list)
        
        # We expect at least 1 result because the ingestion already downloaded jobs
        assert len(results) > 0, "No results returned, is vectorization complete?"
        
        # Validate schema of the first result
        first_job = results[0]
        assert "id" in first_job
        assert "title" in first_job
        assert "company" in first_job
        assert "semantic_score" in first_job
        assert first_job["semantic_score"] > 0.0 # Should have a valid score
        
        print(f"\n--- Top Result ---")
        print(f"Title: {first_job['title']}")
        print(f"Company: {first_job['company']}")
        print(f"Score: {first_job['semantic_score']}")
