from __future__ import annotations

from typing import Any

from .base import BaseSource
from ..models import JobPosting, WorkplaceType
from ..normalization import parse_date
from ..text import strip_html


def _compensation(item: dict[str, Any]) -> tuple[float | None, float | None, str | None, str | None]:
    comp = item.get("compensation") or {}
    if not isinstance(comp, dict):
        return None, None, None, None
    summary = comp.get("compensationTierSummary") or comp.get("summaryComponents") or []
    if isinstance(summary, list) and summary:
        first = summary[0] if isinstance(summary[0], dict) else {}
        return first.get("minValue"), first.get("maxValue"), first.get("currencyCode"), first.get("interval")
    return comp.get("min"), comp.get("max"), comp.get("currency"), comp.get("interval")


class AshbySource(BaseSource):
    async def fetch(self, max_pages: int = 3) -> list[JobPosting]:
        token = self.source.board_token
        if not token:
            raise ValueError(f"Ashby source {self.source.name} requires board_token")
        endpoint = self.source.api_url or f"https://api.ashbyhq.com/posting-api/job-board/{token}?includeCompensation=true"
        payload = await self.context.http.get_json(endpoint, rate_limit_per_second=self.source.rate_limit_per_second)
        jobs = payload.get("jobs", []) if isinstance(payload, dict) else []
        output: list[JobPosting] = []
        for item in jobs:
            if not isinstance(item, dict):
                continue
            locations = [str(item.get("location") or "")]
            for secondary in item.get("secondaryLocations") or []:
                if isinstance(secondary, dict):
                    locations.append(str(secondary.get("location") or secondary.get("name") or ""))
                elif secondary:
                    locations.append(str(secondary))
            salary_min, salary_max, currency, interval = _compensation(item)
            is_remote = bool(item.get("isRemote"))
            output.append(
                JobPosting(
                    source=self.source.name,
                    source_type=self.source.source_type,
                    employer_name=self.source.employer_name or token,
                    title=str(item.get("title") or "Untitled role"),
                    department=item.get("department") or item.get("team"),
                    employment_type=item.get("employmentType"),
                    workplace_type=WorkplaceType.REMOTE if is_remote else WorkplaceType.UNKNOWN,
                    location_text=", ".join(filter(None, locations)) or None,
                    description=strip_html(item.get("descriptionPlain") or item.get("descriptionHtml")),
                    posted_date=parse_date(item.get("publishedAt")),
                    salary_min=salary_min,
                    salary_max=salary_max,
                    salary_currency=currency,
                    compensation_period=interval,
                    application_url=str(item.get("applyUrl") or item.get("jobUrl") or self.source.url),
                    canonical_url=str(item.get("jobUrl") or item.get("applyUrl") or self.source.url),
                    source_job_id=str(item.get("id")) if item.get("id") else None,
                    raw=item,
                )
            )
        return output
