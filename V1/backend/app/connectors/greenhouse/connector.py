import time
from datetime import datetime

import httpx

from app.connectors.base import JobConnector
from app.connectors.types import ConnectorResult, ConnectorSearchInput, RawJobPayload
from app.utils.enums import ConnectorId


class GreenhouseConnector(JobConnector):
    id = ConnectorId.GREENHOUSE
    display_name = "Greenhouse"

    def __init__(self, throttle_ms: int = 2000):
        self.throttle_ms = throttle_ms

    def is_available(self) -> bool:
        return True

    def fetch_board(self, slug: str) -> list[RawJobPayload]:
        url = f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true"
        with httpx.Client(timeout=30.0) as client:
            resp = client.get(url)
            resp.raise_for_status()
            data = resp.json()
        jobs = []
        for item in data.get("jobs", []):
            loc = item.get("location") or {}
            location_name = loc.get("name") if isinstance(loc, dict) else str(loc or "")
            jobs.append(
                RawJobPayload(
                    source=self.id,
                    source_job_id=str(item.get("id", "")),
                    title=item.get("title", ""),
                    company=slug,
                    location_raw=location_name,
                    description=item.get("content", ""),
                    source_url=item.get("absolute_url"),
                    apply_url=item.get("absolute_url"),
                    posted_at=self._parse_date(item.get("updated_at") or item.get("first_published")),
                    raw_payload=item,
                )
            )
        return jobs

    def search(self, input: ConnectorSearchInput) -> ConnectorResult:
        start = time.time()
        all_jobs: list[RawJobPayload] = []
        errors = []
        slugs = input.company_slugs or [{"slug": "datadog", "name": "Datadog"}]
        for entry in slugs:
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
            error={"details": errors} if errors and not all_jobs else None,
            duration_ms=int((time.time() - start) * 1000),
        )

    def health_check(self) -> dict:
        try:
            self.fetch_board("datadog")
            return {"id": self.id, "available": True, "status": "ok"}
        except Exception as exc:
            return {"id": self.id, "available": True, "status": "degraded", "error": str(exc)}

    @staticmethod
    def _parse_date(value: str | None) -> datetime | None:
        if not value:
            return None
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
