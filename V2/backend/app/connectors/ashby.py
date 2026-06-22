import httpx
from typing import AsyncGenerator, Dict, Any
from datetime import datetime, timezone
import dateutil.parser
from bs4 import BeautifulSoup
from app.connectors.base import BaseConnector
from app.models.job import Job

class AshbyConnector(BaseConnector):
    @classmethod
    def get_provider_name(cls) -> str:
        return "ashby"

    async def fetch_jobs_for_company(self, slug: str) -> AsyncGenerator[Dict[str, Any], None]:
        if self.use_mocks:
            data = await self.get_mock_data(slug)
            for item in data.get("jobs", []):
                yield item
            return

        url = f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true"
        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                response = await client.get(url)
                if response.status_code == 200:
                    data = response.json()
                    for job in data.get("jobs", []):
                        yield job
            except httpx.RequestError:
                pass

    def _clean_html(self, html: str | None) -> str:
        if not html: return ""
        return BeautifulSoup(html, "html.parser").get_text(separator="\n", strip=True)

    def map_to_job(self, raw: Dict[str, Any], company_name: str, company_slug: str) -> Job:
        job = Job()
        job.source = self.provider_name
        job.source_job_id = str(raw.get("id", ""))
        job.title = raw.get("title", "")
        job.company = company_name
        job.source_url = raw.get("jobUrl", "")
        job.apply_url = raw.get("jobUrl", "")
        
        # Parse timestamp
        published_at = raw.get("publishedAt")
        updated_at = raw.get("updatedAt")
        
        target_time = published_at or updated_at
        if target_time:
            try:
                job.posted_at = dateutil.parser.isoparse(target_time)
            except ValueError:
                job.posted_at = datetime.now(timezone.utc)
        else:
            job.posted_at = datetime.now(timezone.utc)
            
        job.location_raw = raw.get("locationName", "")
        job.employment_type = raw.get("employmentType", "")
        
        # Remote info might be in address or custom fields
        address = raw.get("address", {})
        if address and isinstance(address, dict):
            job.city = address.get("city")
            job.region = address.get("addressRegion")
            job.country = address.get("addressCountry")
            
        # Description
        descriptionHtml = raw.get("descriptionHtml", "")
        job.description = descriptionHtml
        job.description_clean = self._clean_html(descriptionHtml)
        
        # Compensation (Ashby specific if includeCompensation=true is used)
        comp = raw.get("compensation", {})
        if comp and isinstance(comp, dict):
            tier = comp.get("compensationTier", {})
            if tier:
                job.salary_min = float(tier.get("minimum", 0)) if tier.get("minimum") else None
                job.salary_max = float(tier.get("maximum", 0)) if tier.get("maximum") else None
                job.salary_currency = tier.get("currency", "")
                
        job.raw_payload = raw
        return job
