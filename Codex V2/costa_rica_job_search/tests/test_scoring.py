from __future__ import annotations

from datetime import date, timedelta

from job_search.models import Eligibility, JobPosting, JobStatus, SourceType, WorkplaceType
from job_search.scoring import score_job


def test_strong_databricks_sales_role_scores_high(config) -> None:
    job = JobPosting(
        source="test",
        source_type=SourceType.EMPLOYER,
        employer_name="Example",
        title="Regional Sales Director, LATAM",
        seniority="director",
        workplace_type=WorkplaceType.REMOTE,
        costa_rica_eligible=Eligibility.YES,
        status=JobStatus.ACTIVE,
        location_text="Remote - Latin America",
        description=(
            "Lead a team selling Databricks lakehouse and Microsoft Azure data platform solutions "
            "to enterprise accounts across Latin America. Own expansion, renewals and adoption."
        ),
        posted_date=date.today() - timedelta(days=3),
        application_url="https://example.com/jobs/1",
    )
    score_job(job, config)
    assert job.match_score >= 75
    assert job.role_score == 30


def test_entry_level_sdr_is_penalized(config) -> None:
    job = JobPosting(
        source="test",
        source_type=SourceType.EMPLOYER,
        employer_name="Example",
        title="Junior SDR",
        location_text="Costa Rica",
        costa_rica_eligible=Eligibility.YES,
        status=JobStatus.ACTIVE,
        description="Entry level outbound prospecting for SaaS.",
        application_url="https://example.com/jobs/2",
    )
    score_job(job, config)
    assert job.match_score < 50


def test_expired_job_scores_zero(config) -> None:
    job = JobPosting(
        source="test",
        source_type=SourceType.EMPLOYER,
        employer_name="Example",
        title="Sales Director",
        location_text="Costa Rica",
        status=JobStatus.EXPIRED,
        description="Cloud sales",
        application_url="https://example.com/jobs/3",
    )
    score_job(job, config)
    assert job.match_score == 0
