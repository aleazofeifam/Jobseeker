"""Geografía: distancia desde Tres Ríos, categorías de traslado y prioridades de zona.

Las coordenadas del diccionario local son aproximadas (centros de distrito) y
sirven para clasificar por rangos de distancia, no para navegación.
"""
from __future__ import annotations

import logging
import math
import time
from typing import Optional

from job_search.models import WorkplaceType
from job_search.normalize import normalize_text
from job_search.settings import GeoConfig, env

log = logging.getLogger(__name__)

# ── gazetteer local (lat, lon) ────────────────────────────────
GAM_PLACES: dict[str, tuple[float, float]] = {
    "tres rios": (9.9061, -83.9869),
    "la union": (9.9061, -83.9869),
    "curridabat": (9.9147, -84.0316),
    "san pedro": (9.9345, -84.0509),
    "montes de oca": (9.9345, -84.0509),
    "cartago": (9.8644, -83.9194),
    "la lima": (9.8730, -83.9530),
    "zona franca la lima": (9.8730, -83.9530),
    "calle blancos": (9.9553, -84.0672),
    "goicoechea": (9.9489, -84.0565),
    "guadalupe": (9.9489, -84.0565),
    "moravia": (9.9614, -84.0490),
    "san jose": (9.9325, -84.0796),
    "sabana": (9.9358, -84.1003),
    "rohrmoser": (9.9432, -84.1155),
    "escazu": (9.9189, -84.1400),
    "santa ana": (9.9326, -84.1826),
    "heredia": (9.9981, -84.1198),
    "belen": (9.9764, -84.1893),
    "barreal": (9.9850, -84.1350),
    "san francisco de heredia": (9.9906, -84.1290),
    "america free zone": (9.9857, -84.1119),
    "afz": (9.9857, -84.1119),
    "la aurora": (9.9723, -84.1210),
    "lagunilla": (9.9666, -84.1290),
    "alajuela": (10.0163, -84.2117),
    "el coyol": (9.9989, -84.2760),
}

PRIORITY_ZONES: dict[int, list[str]] = {
    1: ["tres rios", "la union", "curridabat", "san pedro", "montes de oca", "cartago",
        "zona franca la lima", "la lima", "calle blancos", "goicoechea", "moravia"],
    2: ["san jose", "sabana", "rohrmoser", "escazu", "santa ana"],
    3: ["heredia", "belen", "barreal", "san francisco de heredia", "america free zone",
        "afz", "la aurora", "lagunilla"],
}

COUNTRY_TOKENS: dict[str, str] = {
    "costa rica": "Costa Rica", "united states": "United States", "usa": "United States",
    "u s a": "United States", "estados unidos": "United States", "canada": "Canada",
    "mexico": "Mexico", "brazil": "Brazil", "brasil": "Brazil", "colombia": "Colombia",
    "argentina": "Argentina", "chile": "Chile", "peru": "Peru", "panama": "Panama",
    "guatemala": "Guatemala", "spain": "Spain", "espana": "Spain",
    "united kingdom": "United Kingdom", "germany": "Germany", "france": "France",
    "poland": "Poland", "india": "India", "ireland": "Ireland", "portugal": "Portugal",
    "netherlands": "Netherlands", "singapore": "Singapore", "australia": "Australia",
    "philippines": "Philippines", "uruguay": "Uruguay", "ecuador": "Ecuador",
    "honduras": "Honduras", "el salvador": "El Salvador", "nicaragua": "Nicaragua",
    "dominican republic": "Dominican Republic",
}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def commute_category(distance_km: Optional[float], workplace: WorkplaceType) -> str:
    if workplace == WorkplaceType.REMOTE:
        return "remoto"
    if distance_km is None:
        return "desconocido"
    if distance_km <= 12:
        return "muy cerca"
    if distance_km <= 22:
        return "cerca"
    if distance_km <= 35:
        return "moderado"
    return "lejos"


def detect_country(location_text: str) -> Optional[str]:
    t = normalize_text(location_text)
    # tokens más largos primero para evitar falsos positivos
    for token in sorted(COUNTRY_TOKENS, key=len, reverse=True):
        if token in t:
            return COUNTRY_TOKENS[token]
    if "san jose" in t and ("cr" in t.split() or "costa" in t):
        return "Costa Rica"
    return None


def find_gam_place(location_text: str) -> Optional[tuple[str, float, float]]:
    t = normalize_text(location_text)
    for place in sorted(GAM_PLACES, key=len, reverse=True):
        if place in t:
            lat, lon = GAM_PLACES[place]
            return place, lat, lon
    return None


def priority_zone(location_text: str) -> Optional[int]:
    t = normalize_text(location_text)
    for prio, places in PRIORITY_ZONES.items():
        if any(p in t for p in places):
            return prio
    return None


class Geocoder:
    """Distancias offline con gazetteer; Nominatim opcional con caché y 1 req/seg."""

    def __init__(self, cfg: GeoConfig, cache_get=None, cache_set=None) -> None:
        self.cfg = cfg
        self._cache_get = cache_get or (lambda key: None)
        self._cache_set = cache_set or (lambda key, val: None)
        self._nominatim = None
        self._last_call = 0.0

    def _nominatim_lookup(self, query: str) -> Optional[tuple[float, float]]:
        cached = self._cache_get(query)
        if cached is not None:
            return cached if cached != (0.0, 0.0) else None
        try:
            if self._nominatim is None:
                from geopy.geocoders import Nominatim  # import diferido

                ua = env("NOMINATIM_USER_AGENT", "job-search-cr")
                email = env("NOMINATIM_EMAIL")
                if email:
                    ua = f"{ua} ({email})"
                self._nominatim = Nominatim(user_agent=ua, timeout=10)
            wait = 1.1 - (time.monotonic() - self._last_call)
            if wait > 0:
                time.sleep(wait)  # política de uso de Nominatim: máx 1 req/seg
            self._last_call = time.monotonic()
            loc = self._nominatim.geocode(query)
            coords = (loc.latitude, loc.longitude) if loc else None
        except Exception as exc:  # nunca romper el pipeline por geocoding
            log.warning("Nominatim falló para '%s': %s", query, exc)
            coords = None
        self._cache_set(query, coords or (0.0, 0.0))
        return coords

    def resolve(self, location_text: str, country: Optional[str]) -> tuple[Optional[float], Optional[float], Optional[float]]:
        """→ (lat, lon, distancia_km desde Tres Ríos). Solo geolocaliza Costa Rica."""
        if country not in (None, "Costa Rica"):
            return None, None, None
        hit = find_gam_place(location_text)
        if hit:
            _, lat, lon = hit
        elif country == "Costa Rica" and self.cfg.use_nominatim and location_text.strip():
            coords = self._nominatim_lookup(f"{location_text}, Costa Rica")
            if not coords:
                return None, None, None
            lat, lon = coords
        else:
            return None, None, None
        dist = haversine_km(self.cfg.base_lat, self.cfg.base_lon, lat, lon)
        return lat, lon, round(dist, 1)
