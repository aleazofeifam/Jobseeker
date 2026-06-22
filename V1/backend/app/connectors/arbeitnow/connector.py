import time
from datetime import datetime

import httpx

from app.connectors.base import JobConnector
from app.connectors.types import ConnectorResult, ConnectorSearchInput, RawJobPayload
from app.pipeline.query_expansion import matches_any_keyword
from app.utils.enums import ConnectorId


class ArbeitnowConnector(JobConnector):
    id = ConnectorId.ARBEITNOW
    display_name = "Arbeitnow"
    API_URL = "https://www.arbeitnow.com/api/job-board-api"

    def is_available(self) -> bool:
        return True

    def search(self, input: ConnectorSearchInput) -> ConnectorResult:
        start = time.time()
        try:
            with httpx.Client(timeout=30.0) as client:
                resp = client.get(self.API_URL)
                resp.raise_for_status()
                data = resp.json()
            jobs = []
            for item in data.get("data", []):
                jobs.append(
                    RawJobPayload(
                        source=self.id,
                        source_job_id=item.get("slug", ""),
                        title=item.get("title", ""),
                        company=item.get("company_name", ""),
                        location_raw=item.get("location"),
                        description=item.get("description", ""),
                        source_url=item.get("url"),
                        apply_url=item.get("url"),
                        remote_type="remote" if item.get("remote") else "unknown",
                        raw_payload=item,
                    )
                )
            filtered = self._filter(jobs, input)
            return ConnectorResult(
                source=self.id,
                status="success" if filtered else "empty",
                jobs=filtered[: input.limit],
                duration_ms=int((time.time() - start) * 1000),
            )
        except Exception as exc:
            return ConnectorResult(
                source=self.id,
                status="error",
                jobs=[],
                error={"message": str(exc)},
                duration_ms=int((time.time() - start) * 1000),
            )

    def _filter(self, jobs: list[RawJobPayload], input: ConnectorSearchInput) -> list[RawJobPayload]:
        # Arbeitnow has no server-side search; match ANY significant keyword token.
        keywords = input.include_keywords or ([input.keywords] if input.keywords else [])
        if not keywords:
            return jobs
        return [
            j
            for j in jobs
            if matches_any_keyword(f"{j.title} {j.company} {j.description}", keywords)
        ]
