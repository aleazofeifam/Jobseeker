import time
from datetime import datetime

import httpx

from app.connectors.base import JobConnector
from app.connectors.types import ConnectorResult, ConnectorSearchInput, RawJobPayload
from app.utils.enums import ConnectorId


class AshbyConnector(JobConnector):
    id = ConnectorId.ASHBY
    display_name = "Ashby"

    def __init__(self, throttle_ms: int = 2000):
        self.throttle_ms = throttle_ms

    def is_available(self) -> bool:
        return True

    def fetch_board(self, slug: str) -> list[RawJobPayload]:
        url = f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true"
        with httpx.Client(timeout=30.0) as client:
            resp = client.get(url)
            resp.raise_for_status()
            data = resp.json()
        jobs = []
        for item in data.get("jobs", []):
            loc = item.get("location") or ""
            comp = item.get("compensation") or {}
            jobs.append(
                RawJobPayload(
                    source=self.id,
                    source_job_id=item.get("id", ""),
                    title=item.get("title", ""),
                    company=slug,
                    location_raw=loc,
                    description=item.get("descriptionPlain", item.get("descriptionHtml", "")),
                    source_url=item.get("jobUrl"),
                    apply_url=item.get("applyUrl") or item.get("jobUrl"),
                    posted_at=self._parse_date(item.get("publishedAt")),
                    employment_type=item.get("employmentType", "unknown"),
                    salary_min=comp.get("min"),
                    salary_max=comp.get("max"),
                    salary_currency=comp.get("currency"),
                    raw_payload=item,
                )
            )
        return jobs

    def search(self, input: ConnectorSearchInput) -> ConnectorResult:
        start = time.time()
        all_jobs: list[RawJobPayload] = []
        errors = []
        for entry in input.company_slugs or []:
            slug = entry.get("slug", "")
            try:
                board_jobs = self.fetch_board(slug)
                for job in board_jobs:
                    job.company = entry.get("name", slug)
                all_jobs.extend(board_jobs)
                time.sleep(self.throttle_ms / 1000)
            except Exception as exc:
                errors.append({"slug": slug, "error": str(exc)})
        status = "success" if all_jobs else ("error" if errors else "empty")
        return ConnectorResult(
            source=self.id,
            status=status,
            jobs=all_jobs[: input.limit],
            duration_ms=int((time.time() - start) * 1000),
        )

    @staticmethod
    def _parse_date(value: str | None) -> datetime | None:
        if not value:
            return None
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
