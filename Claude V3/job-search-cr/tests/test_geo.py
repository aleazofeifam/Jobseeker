"""Pruebas de distancias y categorías de traslado desde Tres Ríos."""
from job_search.geo import (
    GAM_PLACES, commute_category, detect_country, find_gam_place, haversine_km,
    priority_zone,
)
from job_search.models import WorkplaceType

BASE = GAM_PLACES["tres rios"]


def _dist(place: str) -> float:
    lat, lon = GAM_PLACES[place]
    return haversine_km(BASE[0], BASE[1], lat, lon)


def test_cartago_is_muy_cerca():
    d = _dist("cartago")
    assert d <= 12
    assert commute_category(d, WorkplaceType.ONSITE) == "muy cerca"


def test_san_jose_is_muy_cerca():
    d = _dist("san jose")
    assert d <= 12
    assert commute_category(d, WorkplaceType.ONSITE) == "muy cerca"


def test_escazu_is_cerca():
    d = _dist("escazu")
    assert 12 < d <= 22
    assert commute_category(d, WorkplaceType.ONSITE) == "cerca"


def test_heredia_is_cerca_o_moderado():
    d = _dist("heredia")
    assert commute_category(d, WorkplaceType.ONSITE) in ("cerca", "moderado")


def test_remote_category():
    assert commute_category(None, WorkplaceType.REMOTE) == "remoto"


def test_detect_country():
    assert detect_country("San José, Costa Rica") == "Costa Rica"
    assert detect_country("Austin, Texas, United States") == "United States"
    assert detect_country("Remote") is None


def test_find_gam_place_and_priority_zone():
    hit = find_gam_place("Oficinas en Curridabat, San José")
    assert hit is not None and hit[0] == "curridabat"
    assert priority_zone("Curridabat") == 1
    assert priority_zone("Escazú, San José") == 2
    assert priority_zone("Belén, Heredia") == 3
