from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, Field, model_validator

from .models import SourceType


class SourceConfig(BaseModel):
    name: str
    url: str
    source_type: SourceType = SourceType.EMPLOYER
    employer_name: str | None = None
    ats: str = "auto"
    board_token: str | None = None
    company_id: str | None = None
    api_url: str | None = None
    enabled: bool = True
    use_playwright: bool = False
    rate_limit_per_second: float = 0.5
    max_pages: int | None = None
    headers: dict[str, str] = Field(default_factory=dict)


class HttpConfig(BaseModel):
    timeout_seconds: float = 25.0
    connect_timeout_seconds: float = 10.0
    retries: int = 3
    backoff_base_seconds: float = 1.0
    concurrency: int = 8
    user_agent: str = (
        "CostaRicaJobSearch/1.0 (+local personal job monitoring; respectful rate limits)"
    )
    respect_robots_txt: bool = True


class GeocodingConfig(BaseModel):
    enabled: bool = False
    provider: Literal["nominatim", "google"] = "nominatim"
    google_api_key_env: str = "GOOGLE_MAPS_API_KEY"
    nominatim_user_agent: str = "costa-rica-job-search-local"
    cache_file: str = "data/geocode_cache.json"


class VerificationConfig(BaseModel):
    enabled: bool = True
    max_jobs_per_source: int = 60
    require_apply_indicator: bool = True
    consecutive_misses_to_expire: int = 2


class AlertConfig(BaseModel):
    enabled: bool = False
    min_score: float = 75.0
    email_enabled: bool = False
    slack_enabled: bool = False
    telegram_enabled: bool = False
    priority_employers: list[str] = Field(default_factory=list)


class PathsConfig(BaseModel):
    database: str = "output/jobs.sqlite"
    output_dir: str = "output"
    report_file: str = "output/report.html"


class ScoringConfig(BaseModel):
    role_weight: float = 30
    industry_weight: float = 20
    seniority_weight: float = 15
    location_weight: float = 15
    transferability_weight: float = 10
    freshness_weight: float = 10
    high_priority_threshold: float = 75


class SearchConfig(BaseModel):
    positive_role_keywords: list[str]
    technology_keywords: list[str]
    priority_1_locations: list[str]
    priority_2_locations: list[str]
    priority_3_locations: list[str]
    accepted_remote_regions: list[str]
    rejected_location_phrases: list[str]
    sources: list[SourceConfig]


class AppConfig(BaseModel):
    http: HttpConfig = Field(default_factory=HttpConfig)
    geocoding: GeocodingConfig = Field(default_factory=GeocodingConfig)
    verification: VerificationConfig = Field(default_factory=VerificationConfig)
    alerts: AlertConfig = Field(default_factory=AlertConfig)
    paths: PathsConfig = Field(default_factory=PathsConfig)
    scoring: ScoringConfig = Field(default_factory=ScoringConfig)
    search: SearchConfig

    @model_validator(mode="after")
    def unique_source_names(self) -> "AppConfig":
        names = [source.name.lower() for source in self.search.sources]
        if len(names) != len(set(names)):
            raise ValueError("Source names in config.yaml must be unique")
        return self


def load_config(path: str | Path = "config.yaml") -> AppConfig:
    config_path = Path(path)
    if not config_path.exists():
        package_default = Path(__file__).resolve().parent / "default_config.yaml"
        if package_default.exists():
            config_path = package_default
        else:
            raise FileNotFoundError(f"Configuration file not found: {path}")
    with config_path.open("r", encoding="utf-8") as handle:
        raw: dict[str, Any] = yaml.safe_load(handle)
    return AppConfig.model_validate(raw)
