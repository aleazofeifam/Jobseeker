from __future__ import annotations

from job_search.location import commute_category, haversine_km
from job_search.models import WorkplaceType


def test_haversine_zero() -> None:
    assert haversine_km(9.9, -84.0, 9.9, -84.0) == 0


def test_commute_categories() -> None:
    assert commute_category(10, WorkplaceType.ONSITE) == "Muy cerca"
    assert commute_category(20, WorkplaceType.HYBRID) == "Cerca"
    assert commute_category(30, WorkplaceType.ONSITE) == "Moderado"
    assert commute_category(40, WorkplaceType.ONSITE) == "Lejos"
    assert commute_category(None, WorkplaceType.REMOTE) == "Remote"
