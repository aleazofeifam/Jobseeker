"""Pruebas del sistema de scoring."""
from datetime import date, timedelta

from job_search import scoring
from job_search.models import Eligibility, WorkplaceType
from job_search.normalize import extract_technologies


def _score(title: str, description: str, *, workplace=WorkplaceType.REMOTE,
           zone=None, eligibility=Eligibility.YES, region="Costa Rica",
           posted=None) -> int:
    posted = posted or date.today() - timedelta(days=3)
    techs = extract_technologies(f"{title}\n{description}")
    role = scoring.role_score(title, description)
    industry = scoring.industry_score(techs)
    seniority = scoring.seniority_score(
        __import__("job_search.normalize", fromlist=["extract_seniority"]).extract_seniority(title, description))
    location = scoring.location_score(workplace, zone, eligibility, region)
    transfer = scoring.transfer_score(f"{title}\n{description}")
    fresh = scoring.freshness_score(posted)
    adj, _ = scoring.bonuses_and_penalties(title, description, techs, eligibility,
                                           posted, verified_active=None)
    return scoring.total_score(role=role, industry=industry, seniority=seniority,
                               location=location, transfer=transfer, freshness=fresh,
                               adjustments=adj)


def test_databricks_like_enterprise_ae_scores_high():
    score = _score(
        "Enterprise Account Executive - LATAM",
        "Sell the Databricks lakehouse platform on Azure to enterprise accounts in "
        "Latin America. Drive expansion and renewals with strategic accounts. "
        "SaaS and cloud data platform experience required.",
    )
    assert score >= 75


def test_sdr_role_is_penalized_below_50():
    score = _score(
        "Sales Development Representative",
        "Entry level SDR role doing outbound prospecting and cold calling.",
    )
    assert score < 50


def test_us_only_location_zeroes_location_and_penalizes():
    eligible = _score("Sales Director", "Cloud sales leadership.",
                      eligibility=Eligibility.YES, region="Worldwide")
    blocked = _score("Sales Director", "Cloud sales leadership.",
                     eligibility=Eligibility.NO, region=None)
    assert blocked < eligible - 25


def test_stale_posting_loses_points():
    fresh = _score("Sales Director", "Cloud sales.", posted=date.today() - timedelta(days=2))
    stale = _score("Sales Director", "Cloud sales.", posted=date.today() - timedelta(days=60))
    assert stale < fresh


def test_scores_clamped_0_100():
    assert 0 <= _score("Warehouse Operator", "Forklift, assembly line, manufacturing plant.",
                       eligibility=Eligibility.NO, region=None) <= 100
