from datetime import datetime, timezone

import pytest

from app.connectors.types import RawJobPayload
from app.pipeline.dedupe.pipeline import dedupe_jobs
from app.pipeline.inference.eligibility import infer_eligibility_fields
from app.pipeline.normalizer import normalize_raw_job
from app.pipeline.query_expansion import expand_query
from app.utils.fingerprint import compute_canonical_fingerprint


def test_fingerprint_stable():
    fp1 = compute_canonical_fingerprint("Datadog", "Account Executive", "US", "New York")
    fp2 = compute_canonical_fingerprint("datadog", "account executive", "US", "new york")
    assert fp1 == fp2


def test_query_expansion():
    keywords = expand_query("Account Executive SaaS")
    assert "account executive" in keywords
    assert "enterprise account executive" in keywords


def test_eligibility_us_only():
    result = infer_eligibility_fields(
        "Must be located in the US. No visa sponsorship.",
        "Remote, US",
        "remote",
    )
    assert result["remote_scope"] == "us_only"
    assert result["eligibility_flag"] == "us_only"


def test_dedupe_merges_similar():
    raw1 = RawJobPayload(
        source="greenhouse",
        source_job_id="1",
        title="Enterprise Account Executive",
        company="Datadog",
        location_raw="Remote, US",
        apply_url="https://boards.greenhouse.io/datadog/jobs/1",
    )
    raw2 = RawJobPayload(
        source="remotive",
        source_job_id="2",
        title="Enterprise Account Executive",
        company="Datadog",
        location_raw="Remote, US",
        apply_url="https://remotive.com/job/1",
    )
    jobs = dedupe_jobs([normalize_raw_job(raw1), normalize_raw_job(raw2)])
    assert len(jobs) == 1
    assert len(jobs[0].source_records) == 2


def test_dedupe_handles_mixed_naive_and_aware_datetimes():
    """Regression: real sources mix tz-aware and tz-naive posted_at; dedupe must not crash."""
    raw1 = RawJobPayload(
        source="greenhouse",
        source_job_id="1",
        title="Account Executive",
        company="Datadog",
        location_raw="Remote, US",
        apply_url="https://boards.greenhouse.io/datadog/jobs/1",
        posted_at=datetime(2026, 1, 1, tzinfo=timezone.utc),  # aware
    )
    raw2 = RawJobPayload(
        source="remotive",
        source_job_id="2",
        title="Account Executive",
        company="Datadog",
        location_raw="Remote, US",
        apply_url="https://remotive.com/job/1",
        posted_at=datetime(2026, 2, 1),  # naive
    )
    jobs = dedupe_jobs([normalize_raw_job(raw1), normalize_raw_job(raw2)])
    assert len(jobs) == 1
    assert jobs[0].posted_at is not None


def test_normalize_job():
    raw = RawJobPayload(
        source="greenhouse",
        source_job_id="1",
        title="Solutions Architect",
        company="Stripe",
        location_raw="Remote, Worldwide",
        description="Work from anywhere. Visa sponsorship available.",
    )
    job = normalize_raw_job(raw)
    assert job.canonical_fingerprint
    assert job.normalized_company == "stripe"
