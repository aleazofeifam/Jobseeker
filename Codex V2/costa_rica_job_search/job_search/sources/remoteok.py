from __future__ import annotations

from .base import BaseSource
from ..models import JobPosting, WorkplaceType
from ..normalization import parse_date
from ..text import strip_html


class RemoteOkSource(BaseSource):
    async def fetch(self, max_pages: int = 3) -> list[JobPosting]:
        endpoint = self.source.api_url or "https://remoteok.com/api"
        payload = await self.context.http.get_json(
            endpoint,
            rate_limit_per_second=max(0.2, self.source.rate_limit_per_second),
            headers={"Accept": "application/json", **self.source.headers},
        )
        output: list[JobPosting] = []
        for item in payload if isinstance(payload, list) else []:
            if not isinstance(item, dict) or "position" not in item:
                continue
            url = item.get("apply_url") or item.get("url") or self.source.url
            if isinstance(url, str) and url.startswith("/"):
                url = f"https://remoteok.com{url}"
            output.append(
                JobPosting(
                    source=self.source.name,
                    source_type=self.source.source_type,
                    employer_name=item.get("company"),
                    title=str(item.get("position")),
                    workplace_type=WorkplaceType.REMOTE,
                    location_text=item.get("location") or "Remote",
                    remote_region=item.get("location"),
                    description=strip_html(item.get("description")),
                    technologies=[str(tag) for tag in item.get("tags", [])],
                    salary_min=item.get("salary_min"),
                    salary_max=item.get("salary_max"),
                    salary_currency="USD" if item.get("salary_min") or item.get("salary_max") else None,
                    posted_date=parse_date(item.get("date") or item.get("epoch")),
                    application_url=str(url),
                    canonical_url=str(item.get("url") or url),
                    source_job_id=str(item.get("id")) if item.get("id") else None,
                    raw=item,
                )
            )
        return output
