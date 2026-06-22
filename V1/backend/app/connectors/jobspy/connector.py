import time

from app.connectors.base import JobConnector
from app.connectors.types import ConnectorResult, ConnectorSearchInput, RawJobPayload
from app.utils.enums import ConnectorId


class JobSpyConnector(JobConnector):
    id = ConnectorId.JOBSPY
    display_name = "JobSpy (best-effort)"

    def __init__(self, enabled: bool = False):
        self.enabled = enabled

    def is_available(self) -> bool:
        return self.enabled

    def search(self, input: ConnectorSearchInput) -> ConnectorResult:
        if not self.enabled:
            return ConnectorResult(source=self.id, status="empty", jobs=[], duration_ms=0)
        start = time.time()
        try:
            from jobspy import scrape_jobs

            df = scrape_jobs(
                site_name=["indeed", "linkedin", "glassdoor"],
                search_term=input.keywords or "software engineer",
                location=input.location or "remote",
                results_wanted=min(input.limit, 25),
                hours_old=72,
            )
            jobs = []
            for _, row in df.iterrows():
                jobs.append(
                    RawJobPayload(
                        source=self.id,
                        source_job_id=str(row.get("id", "")),
                        title=str(row.get("title", "")),
                        company=str(row.get("company", "")),
                        location_raw=str(row.get("location", "")),
                        description=str(row.get("description", "")),
                        source_url=str(row.get("job_url", "")),
                        apply_url=str(row.get("job_url_direct") or row.get("job_url", "")),
                        raw_payload=row.to_dict(),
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
