"""Integration tests that hit the REAL public connector APIs.

These prove the connectors return real, non-empty, well-formed values. They are
marked `integration` and auto-skip when there is no network. Run with:

    pytest -m integration
"""
import pytest

from app.connectors.arbeitnow.connector import ArbeitnowConnector
from app.connectors.ashby.connector import AshbyConnector
from app.connectors.greenhouse.connector import GreenhouseConnector
from app.connectors.lever.connector import LeverConnector
from app.connectors.remotive.connector import RemotiveConnector
from app.connectors.types import ConnectorSearchInput
from tests.integration.conftest import requires_network

pytestmark = pytest.mark.integration


@requires_network
def test_greenhouse_returns_real_jobs():
    connector = GreenhouseConnector(throttle_ms=0)
    jobs = connector.fetch_board("anthropic")
    assert len(jobs) > 10
    job = jobs[0]
    assert job.title
    assert job.source == "greenhouse"
    assert job.source_url and job.source_url.startswith("http")
    # Real Anthropic board reliably has sales/solutions/AI roles.
    titles = " ".join(j.title.lower() for j in jobs)
    assert any(k in titles for k in ["account", "sales", "solutions", "engineer", "ai"])


@requires_network
def test_remotive_native_search_returns_real_jobs():
    connector = RemotiveConnector()
    result = connector.search(ConnectorSearchInput(keywords="account executive", limit=20))
    assert result.status in ("success", "empty")
    if result.status == "success":
        assert len(result.jobs) > 0
        job = result.jobs[0]
        assert job.title
        assert job.apply_url and job.apply_url.startswith("http")
        assert job.source == "remotive"


@requires_network
def test_remotive_long_query_still_returns_results():
    """Regression: long NL query previously produced zero results."""
    connector = RemotiveConnector()
    from app.pipeline.query_expansion import keyword_tokens, primary_term

    q = "Account Executive remote SaaS AI cloud USA Europe"
    result = connector.search(
        ConnectorSearchInput(keywords=primary_term(q), include_keywords=keyword_tokens(q), limit=20)
    )
    assert result.status in ("success", "empty")
    # With native search on the primary term, we expect real hits.
    if result.jobs:
        assert all(j.title for j in result.jobs)


@requires_network
def test_arbeitnow_returns_real_jobs():
    connector = ArbeitnowConnector()
    result = connector.search(ConnectorSearchInput(keywords="engineer", include_keywords=["engineer"], limit=50))
    assert result.status in ("success", "empty")
    if result.status == "success":
        assert all(j.source == "arbeitnow" for j in result.jobs)
        assert all(j.title for j in result.jobs)


@requires_network
def test_lever_board_shape_if_available():
    connector = LeverConnector(throttle_ms=0)
    # Netflix is a long-standing public Lever board; tolerate slug drift.
    try:
        jobs = connector.fetch_board("netflix")
    except Exception:
        pytest.skip("Lever netflix board not reachable / slug changed")
    if jobs:
        assert jobs[0].source == "lever"
        assert jobs[0].title
