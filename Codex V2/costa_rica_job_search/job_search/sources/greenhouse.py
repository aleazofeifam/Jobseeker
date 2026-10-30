from __future__ import annotations


from .base import BaseSource
from ..models import JobPosting
from ..normalization import parse_date
from ..text import strip_html


class GreenhouseSource(BaseSource):
    async def fetch(self, max_pages: int = 3) -> list[JobPosting]:
        token = self.source.board_token
        if not token:
            raise ValueError(f"Greenhouse source {self.source.name} requires board_token")
        endpoint = self.source.api_url or f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true"
        payload = await self.context.http.get_json(
            endpoint,
            rate_limit_per_second=self.source.rate_limit_per_second,
        )
        jobs = payload.get("jobs", []) if isinstance(payload, dict) else []
        output: list[JobPosting] = []
        for item in jobs:
            if not isinstance(item, dict):
                continue
            location = (item.get("location") or {}).get("name") if isinstance(item.get("location"), dict) else None
            departments = item.get("departments") or []
            department = ", ".join(d.get("name", "") for d in departments if isinstance(d, dict)) or None
            content = strip_html(item.get("content"))
            output.append(
                JobPosting(
                    source=self.source.name,
                    source_type=self.source.source_type,
                    employer_name=self.source.employer_name or token,
                    title=str(item.get("title") or "Untitled role"),
                    department=department,
                    location_text=location,
                    description=content,
                    posted_date=parse_date(item.get("updated_at")),
                    application_url=str(item.get("absolute_url") or self.source.url),
                    canonical_url=str(item.get("absolute_url") or self.source.url),
                    source_job_id=str(item.get("id")) if item.get("id") is not None else None,
                    raw=item,
                )
            )
        return output
