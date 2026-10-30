"""Pruebas de deduplicación entre fuentes."""
from job_search.dedupe import description_similarity, mark_duplicates
from job_search.models import Eligibility, JobPosting, SourceType, Status, WorkplaceType


def _job(job_id: str, source: str, stype: SourceType, url: str, *,
         title="Enterprise Account Executive", company="Acme Cloud",
         location="Remote - LATAM", desc="Sell cloud data platform to enterprise accounts "
                                         "across Latin America with quota ownership.") -> JobPosting:
    return JobPosting(
        id=job_id, source=source, source_type=stype, employer_name=company,
        title=title, normalized_title=title.lower(), location_text=location,
        workplace_type=WorkplaceType.REMOTE, costa_rica_eligible=Eligibility.REVIEW,
        eligibility_reason="", description=desc, requirements="",
        application_url=url, canonical_url=url, match_score=80,
        status=Status.ACTIVE,
    )


def test_employer_record_wins_over_job_board():
    employer = _job("a1", "acme", SourceType.EMPLOYER, "https://acme.com/jobs/1")
    board = _job("b1", "remoteok", SourceType.JOB_BOARD, "https://remoteok.com/x/1")
    jobs = mark_duplicates([board, employer])
    by_id = {j.id: j for j in jobs}
    assert by_id["a1"].status == Status.ACTIVE
    assert by_id["b1"].status == Status.REJECTED
    assert "acme.com/jobs/1" in (by_id["b1"].rejection_reason or "")


def test_different_titles_are_not_duplicates():
    a = _job("a1", "acme", SourceType.EMPLOYER, "https://acme.com/jobs/1")
    b = _job("b1", "acme", SourceType.EMPLOYER, "https://acme.com/jobs/2",
             title="Customer Success Director",
             desc="Lead the customer success organization and renewals motion.")
    jobs = mark_duplicates([a, b])
    assert all(j.status == Status.ACTIVE for j in jobs)


def test_similarity_groups_same_description():
    d1 = ("Own the full sales cycle for enterprise customers in Latin America, "
          "partnering with solution architects to grow consumption revenue.")
    d2 = ("Own the full sales cycle for enterprise customers in Latin America, "
          "partnering with solution architects to grow consumption revenue quickly.")
    assert description_similarity(d1, d2) >= 0.8
    a = _job("a1", "acme", SourceType.EMPLOYER, "https://acme.com/jobs/9",
             location="Remote", desc=d1)
    b = _job("b1", "himalayas", SourceType.JOB_BOARD, "https://himalayas.app/j/9",
             location="Remote - Americas", desc=d2)
    jobs = mark_duplicates([a, b])
    by_id = {j.id: j for j in jobs}
    assert by_id["b1"].status == Status.REJECTED
