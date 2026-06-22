import httpx
from typing import AsyncGenerator, Dict, Any
from datetime import datetime, timezone
import dateutil.parser
from bs4 import BeautifulSoup
from app.connectors.base import BaseConnector
from app.models.job import Job

class GreenhouseConnector(BaseConnector):
    @classmethod
    def get_provider_name(cls) -> str:
        return "greenhouse"

    async def fetch_jobs_for_company(self, slug: str) -> AsyncGenerator[Dict[str, Any], None]:
        if self.use_mocks:
            data = await self.get_mock_data(slug)
            for item in data.get("jobs", []):
                yield item
            return

        url = f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true"
        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                response = await client.get(url)
                if response.status_code == 200:
                    data = response.json()
                    for job in data.get("jobs", []):
                        yield job
            except httpx.RequestError:
                pass # Silent fail for now, orchestrator logs errors

    def _clean_html(self, html: str | None) -> str:
        if not html: return ""
        return BeautifulSoup(html, "html.parser").get_text(separator="\n", strip=True)

    def map_to_job(self, raw: Dict[str, Any], company_name: str, company_slug: str) -> Job:
        job = Job()
        job.source = self.provider_name
        job.source_job_id = str(raw.get("id", ""))
        job.title = raw.get("title", "")
        job.company = company_name
        job.source_url = raw.get("absolute_url", "")
        job.apply_url = raw.get("absolute_url", "")
        
        # Parse timestamp
        updated_at = raw.get("updated_at")
        if updated_at:
            try:
                job.posted_at = dateutil.parser.isoparse(updated_at)
            except ValueError:
                job.posted_at = datetime.now(timezone.utc)
        else:
            job.posted_at = datetime.now(timezone.utc)
            
        location = raw.get("location", {}).get("name", "")
        job.location_raw = location
        
        # Initial description
        content = raw.get("content", "")
        job.description = content
        job.description_clean = self._clean_html(content)
        
        # Raw payload
        job.raw_payload = raw
        
        return job
