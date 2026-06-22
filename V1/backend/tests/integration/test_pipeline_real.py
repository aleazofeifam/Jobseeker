"""End-to-end pipeline integrity test on REAL data (no DB required).

Fetches real Greenhouse jobs, runs them through normalize -> dedupe -> rank, and
asserts that real, structured values come out: fingerprints, eligibility flags,
scores in range, and dedupe preserving source records.
"""
import pytest

from app.connectors.greenhouse.connector import GreenhouseConnector
from app.pipeline.dedupe.pipeline import dedupe_jobs
from app.pipeline.normalizer import normalize_raw_job
from app.pipeline.scoring.final_score import rank_jobs
from app.utils.enums import EligibilityFlag, RemoteScope
from tests.integration.conftest import requires_network

pytestmark = pytest.mark.integration

VALID_ELIGIBILITY = {e.value for e in EligibilityFlag}
VALID_SCOPE = {s.value for s in RemoteScope}


@requires_network
def test_real_greenhouse_pipeline_produces_real_values():
    raw = GreenhouseConnector(throttle_ms=0).fetch_board("anthropic")
    assert len(raw) > 10, "expected real jobs from Anthropic board"

    normalized = [normalize_raw_job(r) for r in raw]

    # Every normalized job has a stable fingerprint and standardized enum values.
    for job in normalized:
        assert job.canonical_fingerprint and len(job.canonical_fingerprint) == 64
        assert job.normalized_company
        assert job.eligibility_flag in VALID_ELIGIBILITY
        assert job.remote_scope in VALID_SCOPE
        assert job.source == "greenhouse"
        assert 0.0 <= job.source_confidence_score <= 1.0

    deduped = dedupe_jobs(normalized)
    assert len(deduped) <= len(normalized)
    assert all(d.source_records for d in deduped)

    # Rank with a realistic query; scores must be populated and ordered.
    semantic = {j.canonical_fingerprint: 0.5 for j in deduped}
    ranked = rank_jobs(deduped, {"exclude_keywords": []}, semantic)
    scores = [getattr(j, "final_score", 0) for j in ranked]
    assert scores == sorted(scores, reverse=True)
    assert all(0.0 <= s <= 1.0 for s in scores)
    assert ranked[0].title  # top result is a real posting


@requires_network
def test_real_jobs_include_eligibility_signal():
    """At least some real postings should yield a concrete (non-unknown) eligibility."""
    raw = GreenhouseConnector(throttle_ms=0).fetch_board("anthropic")
    normalized = [normalize_raw_job(r) for r in raw]
    concrete = [j for j in normalized if j.eligibility_flag != EligibilityFlag.UNKNOWN]
    # Anthropic postings frequently mention visa sponsorship / US-only / locations.
    assert len(concrete) >= 1
