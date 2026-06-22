import httpx
from typing import AsyncGenerator, Dict, Any
from datetime import datetime, timezone
from bs4 import BeautifulSoup
from app.connectors.base import BaseConnector
from app.models.job import Job

class LeverConnector(BaseConnector):
    @classmethod
    def get_provider_name(cls) -> str:
        return "lever"

    async def fetch_jobs_for_company(self, slug: str) -> AsyncGenerator[Dict[str, Any], None]:
        if self.use_mocks:
            data = await self.get_mock_data(slug)
            for item in data:
                yield item
            return

        urls = [
            f"https://api.lever.co/v0/postings/{slug}?mode=json",
            f"https://api.eu.lever.co/v0/postings/{slug}?mode=json"
        ]
        async with httpx.AsyncClient(timeout=10.0) as client:
            for url in urls:
                try:
                    response = await client.get(url)
                    if response.status_code == 200:
                        data = response.json()
                        for job in data:
                            yield job
                        break # Stop if we found jobs on US or EU domain
                except httpx.RequestError:
                    continue

    def _clean_html(self, html: str | None) -> str:
        if not html: return ""
        return BeautifulSoup(html, "html.parser").get_text(separator="\n", strip=True)

    def map_to_job(self, raw: Dict[str, Any], company_name: str, company_slug: str) -> Job:
        job = Job()
        job.source = self.provider_name
        job.source_job_id = str(raw.get("id", ""))
        job.title = raw.get("text", "")
        job.company = company_name
        job.source_url = raw.get("hostedUrl", "")
        job.apply_url = raw.get("applyUrl", "")
        
        # Timestamp
        created_at = raw.get("createdAt")
        if created_at:
            job.posted_at = datetime.fromtimestamp(created_at / 1000.0, tz=timezone.utc)
        else:
            job.posted_at = datetime.now(timezone.utc)
            
        # Location / Categories
        categories = raw.get("categories", {})
        job.location_raw = categories.get("location", "")
        job.employment_type = categories.get("commitment", "")
        job.remote_type = categories.get("workplaceType", "")
        
        # Description
        descriptionPlain = raw.get("descriptionPlain", "")
        if not descriptionPlain:
            descriptionPlain = self._clean_html(raw.get("description", ""))
        job.description_clean = descriptionPlain
        job.description = raw.get("description", descriptionPlain)
        
        job.raw_payload = raw
        
        return job
