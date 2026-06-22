import time
from datetime import datetime

import httpx

from app.connectors.base import JobConnector
from app.connectors.types import ConnectorResult, ConnectorSearchInput, RawJobPayload
from app.utils.enums import ConnectorId

API_URL = "https://data.usajobs.gov/api/search"


class USAJobsConnector(JobConnector):
    """Optional US federal jobs connector. Disabled unless an API key is set.

    Low value for SaaS/AI/sales roles but cheap to include. Silently returns empty
    when no credentials are configured so the app never breaks.
    """

    id = ConnectorId.USAJOBS
    display_name = "USAJOBS (optional)"

    def __init__(self, api_key: str | None = None, user_agent: str = "jobsearch-local/0.1"):
        self.api_key = api_key
        self.user_agent = user_agent

    def is_available(self) -> bool:
        return bool(self.api_key)

    def search(self, input: ConnectorSearchInput) -> ConnectorResult:
        if not self.is_available():
            return ConnectorResult(source=self.id, status="empty", jobs=[], duration_ms=0)
        start = time.time()
        try:
            headers = {
                "Host": "data.usajobs.gov",
                "User-Agent": self.user_agent,
                "Authorization-Key": self.api_key or "",
            }
            params = {"Keyword": input.keywords or "", "ResultsPerPage": min(input.limit, 50)}
            with httpx.Client(timeout=30.0) as client:
                resp = client.get(API_URL, headers=headers, params=params)
                resp.raise_for_status()
                data = resp.json()
            jobs = []
            items = data.get("SearchResult", {}).get("SearchResultItems", [])
            for item in items:
                d = item.get("MatchedObjectDescriptor", {})
                pay = (d.get("PositionRemuneration") or [{}])[0]
                jobs.append(
                    RawJobPayload(
                        source=self.id,
                        source_job_id=d.get("PositionID"),
                        title=d.get("PositionTitle", ""),
                        company=d.get("OrganizationName", "US Government"),
                        location_raw=d.get("PositionLocationDisplay"),
                        country_code="US",
                        description=(d.get("UserArea", {}).get("Details", {}) or {}).get("JobSummary", ""),
                        source_url=d.get("PositionURI"),
                        apply_url=d.get("ApplyURI", [None])[0] if d.get("ApplyURI") else d.get("PositionURI"),
                        salary_min=float(pay["MinimumRange"]) if pay.get("MinimumRange") else None,
                        salary_max=float(pay["MaximumRange"]) if pay.get("MaximumRange") else None,
                        salary_currency="USD",
                        raw_payload=d,
                    )
                )
            return ConnectorResult(
                source=self.id,
                status="success" if jobs else "empty",
                jobs=jobs,
                duration_ms=int((time.time() - start) * 1000),
            )
        except Exception as exc:
            return ConnectorResult(
                source=self.id,
                status="error",
                jobs=[],
                error={"message": str(exc), "retryable": True},
                duration_ms=int((time.time() - start) * 1000),
            )
