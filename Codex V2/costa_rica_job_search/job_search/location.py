from __future__ import annotations

import json
import math
import os
from pathlib import Path

from geopy.geocoders import GoogleV3, Nominatim

from .config import AppConfig
from .models import JobPosting, WorkplaceType
from .text import fold_text

BASE_COORDINATES = (9.9066, -83.9876)

# Approximate geographic centroids, used only for straight-line distance classification.
KNOWN_COORDINATES: dict[str, tuple[float, float]] = {
    "tres rios": (9.9066, -83.9876),
    "la union": (9.9210, -83.9910),
    "curridabat": (9.9118, -84.0341),
    "san pedro": (9.9330, -84.0500),
    "montes de oca": (9.9360, -84.0470),
    "cartago": (9.8644, -83.9194),
    "la lima": (9.8830, -83.9430),
    "calle blancos": (9.9510, -84.0660),
    "goicoechea": (9.9560, -84.0530),
    "moravia": (9.9610, -84.0480),
    "san jose": (9.9281, -84.0907),
    "sabana": (9.9361, -84.1115),
    "rohrmoser": (9.9430, -84.1280),
    "escazu": (9.9180, -84.1390),
    "santa ana": (9.9320, -84.1820),
    "heredia": (9.9981, -84.1170),
    "belen": (9.9790, -84.1850),
    "barreal": (9.9930, -84.1510),
    "san francisco de heredia": (10.0020, -84.1290),
    "america free zone": (9.9920, -84.1570),
    "la aurora": (9.9980, -84.1690),
    "lagunilla": (10.0050, -84.1430),
}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0088
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return radius * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def commute_category(distance: float | None, workplace: WorkplaceType) -> str | None:
    if workplace == WorkplaceType.REMOTE:
        return "Remote"
    if distance is None:
        return None
    if distance <= 12:
        return "Muy cerca"
    if distance <= 22:
        return "Cerca"
    if distance <= 35:
        return "Moderado"
    return "Lejos"


class Geocoder:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.cache_path = Path(config.geocoding.cache_file)
        self.cache: dict[str, list[float]] = {}
        if self.cache_path.exists():
            try:
                self.cache = json.loads(self.cache_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                self.cache = {}
        self.nominatim = None
        self.google = None
        if config.geocoding.enabled and config.geocoding.provider == "nominatim":
            self.nominatim = Nominatim(user_agent=config.geocoding.nominatim_user_agent, timeout=15)
        elif config.geocoding.enabled and config.geocoding.provider == "google":
            api_key = os.getenv(config.geocoding.google_api_key_env)
            if api_key:
                self.google = GoogleV3(api_key=api_key, timeout=15)

    def coordinates_for(self, location_text: str | None) -> tuple[float, float] | None:
        folded = fold_text(location_text)
        for name, coordinates in KNOWN_COORDINATES.items():
            if name in folded:
                return coordinates
        if not folded or not self.config.geocoding.enabled:
            return None
        if folded in self.cache:
            lat, lon = self.cache[folded]
            return float(lat), float(lon)
        geocoder = self.nominatim or self.google
        if geocoder:
            result = geocoder.geocode(f"{location_text}, Costa Rica", exactly_one=True)
            if result:
                coordinates = (float(result.latitude), float(result.longitude))
                self.cache[folded] = [coordinates[0], coordinates[1]]
                self._save_cache()
                return coordinates
        return None

    def _save_cache(self) -> None:
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        self.cache_path.write_text(json.dumps(self.cache, indent=2), encoding="utf-8")

    def enrich(self, job: JobPosting) -> JobPosting:
        if job.workplace_type == WorkplaceType.REMOTE:
            job.estimated_commute_category = "Remote"
            return job
        coordinates = None
        if job.latitude is not None and job.longitude is not None:
            coordinates = (job.latitude, job.longitude)
        else:
            coordinates = self.coordinates_for(job.location_text)
            if coordinates:
                job.latitude, job.longitude = coordinates
        if coordinates:
            distance = haversine_km(*BASE_COORDINATES, *coordinates)
            job.distance_from_tres_rios_km = round(distance, 1)
        job.estimated_commute_category = commute_category(job.distance_from_tres_rios_km, job.workplace_type)
        return job
