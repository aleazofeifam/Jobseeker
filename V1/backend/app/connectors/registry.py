import json
from pathlib import Path

from app.config import get_settings
from app.connectors.arbeitnow.connector import ArbeitnowConnector
from app.connectors.ashby.connector import AshbyConnector
from app.connectors.base import JobConnector
from app.connectors.greenhouse.connector import GreenhouseConnector
from app.connectors.jobspy.connector import JobSpyConnector
from app.connectors.lever.connector import LeverConnector
from app.connectors.remotive.connector import RemotiveConnector
from app.connectors.types import RawJobPayload
from app.connectors.usajobs.connector import USAJobsConnector
from app.utils.enums import ConnectorId

MOCK_FIXTURE = Path(__file__).parent / "mock_data" / "sample_jobs.json"


class MockConnector(JobConnector):
    def __init__(self, connector_id: str, display_name: str):
        self.id = connector_id
        self.display_name = display_name

    def is_available(self) -> bool:
        return True

    def search(self, input):  # noqa: ANN001
        from app.connectors.types import ConnectorResult

        jobs = []
        if MOCK_FIXTURE.exists():
            data = json.loads(MOCK_FIXTURE.read_text())
            for item in data.get(self.id, []):
                jobs.append(RawJobPayload(**item))
        return ConnectorResult(source=self.id, status="success" if jobs else "empty", jobs=jobs)


def get_connectors() -> dict[str, JobConnector]:
    settings = get_settings()
    if settings.connector_mock_mode:
        return {
            ConnectorId.GREENHOUSE: MockConnector(ConnectorId.GREENHOUSE, "Greenhouse"),
            ConnectorId.LEVER: MockConnector(ConnectorId.LEVER, "Lever"),
            ConnectorId.ASHBY: MockConnector(ConnectorId.ASHBY, "Ashby"),
            ConnectorId.REMOTIVE: MockConnector(ConnectorId.REMOTIVE, "Remotive"),
            ConnectorId.ARBEITNOW: MockConnector(ConnectorId.ARBEITNOW, "Arbeitnow"),
            ConnectorId.JOBSPY: MockConnector(ConnectorId.JOBSPY, "JobSpy"),
        }
    connectors: dict[str, JobConnector] = {}
    if settings.enable_greenhouse:
        connectors[ConnectorId.GREENHOUSE] = GreenhouseConnector(settings.ats_throttle_ms)
    if settings.enable_lever:
        connectors[ConnectorId.LEVER] = LeverConnector(settings.ats_throttle_ms)
    if settings.enable_ashby:
        connectors[ConnectorId.ASHBY] = AshbyConnector(settings.ats_throttle_ms)
    if settings.enable_remotive:
        connectors[ConnectorId.REMOTIVE] = RemotiveConnector()
    if settings.enable_arbeitnow:
        connectors[ConnectorId.ARBEITNOW] = ArbeitnowConnector()
    if settings.enable_jobspy:
        connectors[ConnectorId.JOBSPY] = JobSpyConnector(enabled=True)
    if settings.enable_usajobs:
        connectors[ConnectorId.USAJOBS] = USAJobsConnector(
            api_key=settings.usajobs_api_key, user_agent=settings.usajobs_user_agent
        )
    return connectors
