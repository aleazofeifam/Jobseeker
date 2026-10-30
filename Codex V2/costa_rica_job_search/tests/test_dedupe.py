from __future__ import annotations

from job_search.dedupe import deduplicate_jobs
from job_search.models import JobPosting, SourceType
from job_search.normalization import normalize_job


def make_job(source: str, source_type: SourceType, url: str) -> JobPosting:
    return JobPosting(
        source=source,
        source_type=source_type,
        employer_name="Example Cloud Inc.",
        title="Enterprise Account Executive - LATAM",
        location_text="Remote - Latin America",
        description="Own strategic enterprise accounts and sell cloud data platform solutions across LATAM.",
        application_url=url,
    )


def test_official_employer_wins_over_job_board(config) -> None:
    official = make_job("official", SourceType.EMPLOYER, "https://example.com/jobs/123")
    board = make_job("board", SourceType.JOB_BOARD, "https://board.example/job/abc")
    normalize_job(official, config.search.technology_keywords)
    normalize_job(board, config.search.technology_keywords)
    result = deduplicate_jobs([board, official])
    assert len(result) == 1
    assert result[0].source == "official"
    assert "board" in result[0].secondary_sources
    assert "https://board.example/job/abc" in result[0].alternate_urls


def test_distinct_employers_are_not_merged(config) -> None:
    first = make_job("one", SourceType.EMPLOYER, "https://one.example/job")
    second = make_job("two", SourceType.EMPLOYER, "https://two.example/job")
    second.employer_name = "Other Company"
    normalize_job(first, config.search.technology_keywords)
    normalize_job(second, config.search.technology_keywords)
    assert len(deduplicate_jobs([first, second])) == 2
