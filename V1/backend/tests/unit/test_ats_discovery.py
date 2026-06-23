import pytest

from app.pipeline.companies.ats_discovery import parse_careers_url, slugify_name


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://boards.greenhouse.io/datadog", ("greenhouse", "datadog")),
        ("https://job-boards.greenhouse.io/anthropic", ("greenhouse", "anthropic")),
        ("https://jobs.lever.co/netflix", ("lever", "netflix")),
        ("https://jobs.eu.lever.co/spotify", ("lever", "spotify")),
        ("https://jobs.ashbyhq.com/openai", ("ashby", "openai")),
        ("https://api.ashbyhq.com/posting-api/job-board/stripe", ("ashby", "stripe")),
    ],
)
def test_parse_careers_url(url: str, expected: tuple[str, str]):
    assert parse_careers_url(url) == expected


def test_slugify_name():
    assert slugify_name("Acme Corp.") == "acme-corp"


def test_clamp_long_location():
    from app.pipeline.normalizer import _clamp_str, normalize_raw_job
    from app.connectors.types import RawJobPayload

    long_loc = "Remote; " + "; ".join(f"State {i}, USA" for i in range(100))
    raw = RawJobPayload(
        source="greenhouse",
        source_job_id="123",
        title="Engineer",
        company="Datadog",
        location_raw=long_loc,
        description="Build things",
    )
    normalized = normalize_raw_job(raw)
    assert normalized.location_raw is not None
    assert len(normalized.location_raw) <= 512
