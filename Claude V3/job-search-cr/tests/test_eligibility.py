"""Pruebas de elegibilidad desde Costa Rica."""
from job_search.eligibility import evaluate
from job_search.models import Eligibility, WorkplaceType


def test_us_only_is_rejected():
    elig, reason, _ = evaluate(WorkplaceType.REMOTE, None,
                               "Remote - United States", "This role is US only.")
    assert elig == Eligibility.NO
    assert "Restricción" in reason or "restricción" in reason.lower()


def test_us_work_authorization_is_rejected():
    elig, _, _ = evaluate(WorkplaceType.REMOTE, None, "Remote",
                          "Candidates must have US work authorization.")
    assert elig == Eligibility.NO


def test_remote_costa_rica_is_eligible():
    elig, _, region = evaluate(WorkplaceType.REMOTE, "Costa Rica",
                               "Remote - Costa Rica", "")
    assert elig == Eligibility.YES
    assert region == "Costa Rica"


def test_remote_worldwide_is_eligible():
    elig, _, region = evaluate(WorkplaceType.REMOTE, None, "Remote - Worldwide", "")
    assert elig == Eligibility.YES
    assert region == "Worldwide"


def test_remote_latam_without_country_list_is_review():
    elig, _, region = evaluate(WorkplaceType.REMOTE, None, "Remote - LATAM", "")
    assert elig == Eligibility.REVIEW
    assert region == "LATAM"


def test_remote_americas_is_review_not_reject():
    elig, _, _ = evaluate(WorkplaceType.REMOTE, None, "Remote, Americas", "")
    assert elig == Eligibility.REVIEW


def test_country_enumeration_including_cr_is_eligible():
    elig, _, _ = evaluate(WorkplaceType.REMOTE, None, "Remote - LATAM",
                          "Open to candidates based in: Mexico, Colombia, Costa Rica, Chile.")
    assert elig == Eligibility.YES


def test_country_enumeration_excluding_cr_is_rejected():
    elig, _, _ = evaluate(WorkplaceType.REMOTE, None, "Remote - LATAM",
                          "Open to candidates based in: Mexico, Colombia and Brazil only.")
    assert elig == Eligibility.NO


def test_onsite_abroad_is_not_eligible():
    elig, reason, _ = evaluate(WorkplaceType.ONSITE, "Poland", "Warsaw, Poland", "")
    assert elig == Eligibility.NO
    assert "fuera de Costa Rica" in reason


def test_onsite_costa_rica_is_eligible():
    elig, _, _ = evaluate(WorkplaceType.ONSITE, "Costa Rica", "Heredia, Costa Rica", "")
    assert elig == Eligibility.YES


def test_relocation_outside_cr_is_rejected():
    elig, _, _ = evaluate(WorkplaceType.ONSITE, None, "Austin, TX",
                          "Relocation to Austin required.")
    assert elig == Eligibility.NO
