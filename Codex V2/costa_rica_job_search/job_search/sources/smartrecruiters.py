from __future__ import annotations

import asyncio
from typing import Any

from .base import BaseSource
from ..models import JobPosting
from ..normalization import parse_date
from ..text import strip_html


class SmartRecruitersSource(BaseSource):
    async def fetch(self, max_pages: int = 3) -> list[JobPosting]:
        company = self.source.company_id or self.source.board_token
        if not company:
            raise ValueError(f"SmartRecruiters source {self.source.name} requires company_id")
        base = self.source.api_url or f"https://api.smartrecruiters.com/v1/companies/{company}/postings"
        summaries: list[dict[str, Any]] = []
        page_size = 100
        for page in range(max_pages):
            separator = "&" if "?" in base else "?"
            url = f"{base}{separator}limit={page_size}&offset={page * page_size}"
            payload = await self.context.http.get_json(url, rate_limit_per_second=self.source.rate_limit_per_second)
            content = payload.get("content", []) if isinstance(payload, dict) else []
            summaries.extend(item for item in content if isinstance(item, dict))
            if len(content) < page_size:
                break

        async def detail(item: dict[str, Any]) -> dict[str, Any]:
            posting_id = item.get("id")
            if not posting_id:
                return item
            url = f"https://api.smartrecruiters.com/v1/companies/{company}/postings/{posting_id}"
            try:
                data = await self.context.http.get_json(url, rate_limit_per_second=self.source.rate_limit_per_second)
                return data if isinstance(data, dict) else item
            except Exception:
                return item

        details = await asyncio.gather(*(detail(item) for item in summaries))
        output: list[JobPosting] = []
        for item in details:
            location = item.get("location") or {}
            location_text = ", ".join(
                str(location.get(key)) for key in ["city", "region", "country"] if location.get(key)
            ) if isinstance(location, dict) else str(location)
            sections = item.get("jobAd") or {}
            section_text = " ".join(
                strip_html((sections.get(key) or {}).get("text"))
                for key in ["companyDescription", "jobDescription", "qualifications", "additionalInformation"]
                if isinstance(sections.get(key), dict)
            ) if isinstance(sections, dict) else ""
            apply_url = item.get("applyUrl") or item.get("ref") or self.source.url
            output.append(
                JobPosting(
                    source=self.source.name,
                    source_type=self.source.source_type,
                    employer_name=self.source.employer_name or company,
                    title=str(item.get("name") or "Untitled role"),
                    department=(item.get("department") or {}).get("label") if isinstance(item.get("department"), dict) else item.get("department"),
                    employment_type=(item.get("typeOfEmployment") or {}).get("label") if isinstance(item.get("typeOfEmployment"), dict) else item.get("typeOfEmployment"),
                    location_text=location_text or None,
                    country=location.get("country") if isinstance(location, dict) else None,
                    city=location.get("city") if isinstance(location, dict) else None,
                    description=section_text,
                    posted_date=parse_date(item.get("releasedDate") or item.get("createdOn")),
                    application_url=str(apply_url),
                    canonical_url=str(item.get("ref") or apply_url),
                    source_job_id=str(item.get("id")) if item.get("id") else None,
                    raw=item,
                )
            )
        return output
