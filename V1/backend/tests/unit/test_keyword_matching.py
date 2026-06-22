"""Regression tests for the "no results" bug.

The old connector filter required the ENTIRE natural-language query to be a
substring of a job's title/description, which almost never matched. These tests
lock in the fix: matching is token-based (any significant keyword), and a long
query no longer filters everything out.
"""
from app.connectors.types import ConnectorSearchInput, RawJobPayload
from app.connectors.arbeitnow.connector import ArbeitnowConnector
from app.pipeline.query_expansion import (
    keyword_tokens,
    matches_any_keyword,
    primary_term,
)


def test_keyword_tokens_drops_stopwords():
    tokens = keyword_tokens("Account Executive remote SaaS AI cloud USA Europe")
    assert "account" in tokens
    assert "executive" in tokens
    assert "cloud" in tokens
    # stopwords / geo noise removed
    assert "remote" not in tokens
    assert "usa" not in tokens
    assert "europe" not in tokens


def test_primary_term_prefers_role_phrase():
    assert primary_term("I want an account executive remote role") == "account executive"
    assert primary_term("sales engineer in cloud") == "sales engineer"


def test_matches_any_keyword_partial():
    text = "Enterprise Account Executive for SaaS platform"
    assert matches_any_keyword(text, ["account", "director"]) is True
    assert matches_any_keyword(text, ["nurse", "teacher"]) is False
    assert matches_any_keyword(text, []) is True


def test_full_query_does_not_overfilter():
    """The original bug: full query string never matched. Token match must succeed."""
    long_query = "Account Executive remote SaaS AI cloud USA Europe"
    tokens = keyword_tokens(long_query)
    job_text = "Enterprise Account Executive - Cloud Sales"
    # Old behavior: `long_query in job_text` -> False (bug). New behavior: token match -> True.
    assert (long_query.lower() in job_text.lower()) is False
    assert matches_any_keyword(job_text, tokens) is True


def test_arbeitnow_filter_token_match():
    connector = ArbeitnowConnector()
    jobs = [
        RawJobPayload(source="arbeitnow", source_job_id="1", title="Account Executive", company="X"),
        RawJobPayload(source="arbeitnow", source_job_id="2", title="Nurse Practitioner", company="Y"),
    ]
    out = connector._filter(
        jobs,
        ConnectorSearchInput(keywords="account executive", include_keywords=["account", "executive"]),
    )
    assert len(out) == 1
    assert out[0].title == "Account Executive"


def test_arbeitnow_filter_full_query_no_longer_empties():
    connector = ArbeitnowConnector()
    jobs = [RawJobPayload(source="arbeitnow", source_job_id="1", title="Account Executive", company="X")]
    # Simulate orchestrator passing tokens; full query would have returned [] before.
    out = connector._filter(
        jobs,
        ConnectorSearchInput(
            keywords="account executive remote saas ai cloud usa europe",
            include_keywords=keyword_tokens("account executive remote saas ai cloud usa europe"),
        ),
    )
    assert len(out) == 1
