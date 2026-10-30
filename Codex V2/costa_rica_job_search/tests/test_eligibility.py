from __future__ import annotations

from job_search.eligibility import classify_eligibility
from job_search.models import Eligibility, JobPosting, JobStatus, SourceType, WorkplaceType


def make_job(location: str, description: str = "", workplace: WorkplaceType = WorkplaceType.UNKNOWN) -> JobPosting:
    return JobPosting(
        source="test",
        source_type=SourceType.EMPLOYER,
        employer_name="Example",
        title="Sales Director",
        location_text=location,
        description=description,
        workplace_type=workplace,
        application_url="https://example.com/jobs/1",
    )


def test_costa_rica_is_eligible(config) -> None:
    job = classify_eligibility(make_job("San José, Costa Rica"), config)
    assert job.costa_rica_eligible == Eligibility.YES
    assert job.status == JobStatus.ACTIVE


def test_us_only_is_rejected(config) -> None:
    job = classify_eligibility(make_job("Remote", "Must reside in the United States", WorkplaceType.REMOTE), config)
    assert job.costa_rica_eligible == Eligibility.NO
    assert job.status == JobStatus.REJECTED


def test_americas_requires_review(config) -> None:
    job = classify_eligibility(make_job("Remote - Americas", workplace=WorkplaceType.REMOTE), config)
    assert job.costa_rica_eligible == Eligibility.REVIEW
    assert job.status == JobStatus.REVIEW


def test_remote_costa_rica_is_confirmed(config) -> None:
    job = classify_eligibility(make_job("Remote Costa Rica", workplace=WorkplaceType.REMOTE), config)
    assert job.costa_rica_eligible == Eligibility.YES
