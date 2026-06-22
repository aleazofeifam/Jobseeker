import time
from datetime import datetime

import httpx

from app.connectors.base import JobConnector
from app.connectors.types import ConnectorResult, ConnectorSearchInput, RawJobPayload
from app.utils.enums import ConnectorId


class LeverConnector(JobConnector):
    id = ConnectorId.LEVER
    display_name = "Lever"

    def __init__(self, throttle_ms: int = 2000, use_eu: bool = False):
        self.throttle_ms = throttle_ms
        self.base = "https://api.eu.lever.co" if use_eu else "https://api.lever.co"

    def is_available(self) -> bool:
        return True

    def fetch_board(self, slug: str) -> list[RawJobPayload]:
        url = f"{self.base}/v0/postings/{slug}?mode=json"
        with httpx.Client(timeout=30.0) as client:
            resp = client.get(url)
            resp.raise_for_status()
            data = resp.json()
        jobs = []
        for item in data if isinstance(data, list) else []:
            categories = item.get("categories") or {}
            jobs.append(
                RawJobPayload(
                    source=self.id,
                    source_job_id=item.get("id", ""),
                    title=item.get("text", ""),
                    company=slug,
                    location_raw=(categories.get("location") or [None])[0] if isinstance(categories.get("location"), list) else categories.get("location"),
                    description=item.get("descriptionPlain", item.get("description", "")),
                    source_url=item.get("hostedUrl"),
                    apply_url=item.get("applyUrl") or item.get("hostedUrl"),
                    posted_at=self._parse_ts(item.get("createdAt")),
                    employment_type=(categories.get("commitment") or ["unknown"])[0] if categories.get("commitment") else "unknown",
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
            error={"details": errors} if errors and not all_jobs else None,
            duration_ms=int((time.time() - start) * 1000),
        )

    @staticmethod
    def _parse_ts(value: int | None) -> datetime | None:
        if not value:
            return None
        return datetime.fromtimestamp(value / 1000)
