import time
from datetime import datetime

import httpx

from app.connectors.base import JobConnector
from app.connectors.types import ConnectorResult, ConnectorSearchInput, RawJobPayload
from app.pipeline.query_expansion import matches_any_keyword
from app.utils.enums import ConnectorId


class RemotiveConnector(JobConnector):
    id = ConnectorId.REMOTIVE
    display_name = "Remotive"
    API_URL = "https://remotive.com/api/remote-jobs"

    def is_available(self) -> bool:
        return True

    def search(self, input: ConnectorSearchInput) -> ConnectorResult:
        start = time.time()
        try:
            params = {}
            if input.keywords:
                params["search"] = input.keywords
            with httpx.Client(timeout=30.0) as client:
                resp = client.get(self.API_URL, params=params)
                resp.raise_for_status()
                data = resp.json()
            jobs = []
            for item in data.get("jobs", []):
                jobs.append(
                    RawJobPayload(
                        source=self.id,
                        source_job_id=str(item.get("id", "")),
                        title=item.get("title", ""),
                        company=item.get("company_name", ""),
                        location_raw=item.get("candidate_required_location"),
                        description=item.get("description", ""),
                        source_url=item.get("url"),
                        apply_url=item.get("url"),
                        posted_at=self._parse_date(item.get("publication_date")),
                        salary_min=self._parse_salary(item.get("salary")),
                        remote_type="remote",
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
        # Remotive already filters server-side via ?search=. Only narrow further when
        # explicit include_keywords are provided, matching ANY token (not the full query).
        if not input.include_keywords:
            return jobs
        return [
            j
            for j in jobs
            if matches_any_keyword(f"{j.title} {j.description}", input.include_keywords)
        ]

    @staticmethod
    def _parse_date(value: str | None) -> datetime | None:
        if not value:
            return None
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            return None

    @staticmethod
    def _parse_salary(value: str | None) -> float | None:
        if not value:
            return None
        try:
            return float("".join(c for c in value if c.isdigit() or c == ".") or 0) or None
        except ValueError:
            return None
