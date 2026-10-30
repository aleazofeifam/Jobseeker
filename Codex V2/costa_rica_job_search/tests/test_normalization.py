from __future__ import annotations

from job_search.models import JobPosting, SourceType, WorkplaceType
from job_search.normalization import infer_workplace_type, normalize_job, parse_date
from job_search.text import canonicalize_url, normalize_company, normalize_title


def test_normalize_title_removes_location_noise() -> None:
    assert normalize_title("Senior Enterprise Account Executive - LATAM (Remote)") == "senior enterprise account executive"


def test_company_normalization() -> None:
    assert normalize_company("Example Cloud, Inc.") == "example cloud"


def test_canonicalize_url_removes_tracking() -> None:
    assert canonicalize_url("https://example.com/job/123/?utm_source=x&keep=yes") == "https://example.com/job/123?keep=yes"


def test_parse_epoch_milliseconds() -> None:
    assert str(parse_date(1719878400000)) == "2024-07-02"


def test_infer_remote() -> None:
    assert infer_workplace_type("Remote - Latin America") == WorkplaceType.REMOTE


def test_normalize_job_extracts_technologies(config) -> None:
    job = JobPosting(
        source="test",
        source_type=SourceType.EMPLOYER,
        employer_name="Example",
        title="Enterprise Account Executive",
        location_text="Costa Rica Remote",
        description="Sell Databricks, Azure and data platform solutions in English and Spanish.",
        application_url="https://example.com/jobs/1",
    )
    normalize_job(job, config.search.technology_keywords)
    assert "Databricks" in job.technologies
    assert "English" in job.language_requirements
    assert job.normalized_title == "enterprise account executive"
