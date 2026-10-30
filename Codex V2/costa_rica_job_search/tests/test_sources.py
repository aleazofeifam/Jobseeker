from __future__ import annotations

from typing import Any

import pytest

from job_search.config import SourceConfig
from job_search.models import SourceType, WorkplaceType
from job_search.sources.ashby import AshbySource
from job_search.sources.base import SourceContext
from job_search.sources.greenhouse import GreenhouseSource
from job_search.sources.lever import LeverSource


class FakeHttp:
    def __init__(self, payload: object) -> None:
        self.payload = payload

    async def get_json(self, url: str, **kwargs: Any) -> object:
        return self.payload


@pytest.mark.asyncio
async def test_greenhouse_adapter(config) -> None:
    payload = {
        "jobs": [{
            "id": 123,
            "title": "Enterprise Account Executive",
            "location": {"name": "San José, Costa Rica"},
            "departments": [{"name": "Sales"}],
            "content": "<p>Sell cloud and data solutions.</p>",
            "updated_at": "2026-07-16T10:00:00Z",
            "absolute_url": "https://example.com/jobs/123",
        }]
    }
    source = SourceConfig(name="example", employer_name="Example", url="https://example.com", ats="greenhouse", board_token="example", source_type=SourceType.EMPLOYER)
    adapter = GreenhouseSource(SourceContext(source=source, app_config=config, http=FakeHttp(payload)))  # type: ignore[arg-type]
    jobs = await adapter.fetch()
    assert jobs[0].title == "Enterprise Account Executive"
    assert jobs[0].department == "Sales"
    assert jobs[0].location_text == "San José, Costa Rica"


@pytest.mark.asyncio
async def test_lever_adapter(config) -> None:
    payload = [{
        "id": "abc",
        "text": "Strategic Account Director",
        "categories": {"location": "Remote - Latin America", "team": "Sales", "commitment": "Full-time"},
        "descriptionPlain": "Own enterprise SaaS accounts.",
        "createdAt": 1784160000000,
        "applyUrl": "https://jobs.lever.co/example/abc/apply",
        "hostedUrl": "https://jobs.lever.co/example/abc",
    }]
    source = SourceConfig(name="example", employer_name="Example", url="https://jobs.lever.co/example", ats="lever", board_token="example", source_type=SourceType.EMPLOYER)
    adapter = LeverSource(SourceContext(source=source, app_config=config, http=FakeHttp(payload)))  # type: ignore[arg-type]
    jobs = await adapter.fetch()
    assert jobs[0].source_job_id == "abc"
    assert jobs[0].employment_type == "Full-time"


@pytest.mark.asyncio
async def test_ashby_adapter(config) -> None:
    payload = {"jobs": [{
        "id": "ash-1",
        "title": "Regional Sales Manager",
        "location": "Latin America",
        "department": "Revenue",
        "employmentType": "FullTime",
        "isRemote": True,
        "descriptionPlain": "Lead a distributed sales team.",
        "publishedAt": "2026-07-15",
        "jobUrl": "https://jobs.ashbyhq.com/example/ash-1",
        "applyUrl": "https://jobs.ashbyhq.com/example/ash-1/application",
    }]}
    source = SourceConfig(name="example", employer_name="Example", url="https://jobs.ashbyhq.com/example", ats="ashby", board_token="example", source_type=SourceType.EMPLOYER)
    adapter = AshbySource(SourceContext(source=source, app_config=config, http=FakeHttp(payload)))  # type: ignore[arg-type]
    jobs = await adapter.fetch()
    assert jobs[0].workplace_type == WorkplaceType.REMOTE
    assert jobs[0].department == "Revenue"
