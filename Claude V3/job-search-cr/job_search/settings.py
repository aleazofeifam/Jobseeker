"""Carga de configuración: config.yaml + variables de entorno (.env)."""
from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any, Optional

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field

from job_search.models import SourceType

log = logging.getLogger(__name__)


class SourceConfig(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: str
    connector: str
    source_type: SourceType = SourceType.EMPLOYER
    employer: Optional[str] = None  # nombre visible del empleador (si aplica)
    url: Optional[str] = None       # URL de referencia del portal
    enabled: bool = True
    remote_source: bool = False     # fuente predominantemente remota
    notes: Optional[str] = None
    params: dict[str, Any] = Field(default_factory=dict)


class KeywordsConfig(BaseModel):
    titles: list[str] = Field(default_factory=list)
    industries: list[str] = Field(default_factory=list)


class AlertsConfig(BaseModel):
    enabled: bool = False
    channels: list[str] = Field(default_factory=list)  # email | slack | telegram
    min_score: int = 75
    priority_companies: list[str] = Field(default_factory=list)
    recruiter_roles: list[str] = Field(default_factory=list)


class VerifyConfig(BaseModel):
    enabled: bool = True
    max_checks_per_run: int = 60
    timeout_seconds: float = 15.0


class HttpConfig(BaseModel):
    timeout_seconds: float = 25.0
    max_retries: int = 3
    backoff_base_seconds: float = 1.5
    min_interval_per_host_seconds: float = 1.5
    user_agent: str = (
        "job-search-cr/1.0 (herramienta personal de busqueda de empleo; contacto en .env)"
    )
    respect_robots: bool = True


class GeoConfig(BaseModel):
    base_name: str = "Tres Ríos, La Unión, Cartago, Costa Rica"
    base_lat: float = 9.9061
    base_lon: float = -83.9869
    use_nominatim: bool = False  # fallback online (respetar 1 req/seg)


class Settings(BaseModel):
    model_config = ConfigDict(extra="ignore")

    data_dir: Path = Path("data")
    db_filename: str = "jobs.sqlite"
    sources: list[SourceConfig] = Field(default_factory=list)
    keywords: KeywordsConfig = Field(default_factory=KeywordsConfig)
    scoring: dict[str, Any] = Field(default_factory=dict)
    alerts: AlertsConfig = Field(default_factory=AlertsConfig)
    verify: VerifyConfig = Field(default_factory=VerifyConfig)
    http: HttpConfig = Field(default_factory=HttpConfig)
    geo: GeoConfig = Field(default_factory=GeoConfig)

    @property
    def db_path(self) -> Path:
        return self.data_dir / self.db_filename

    def source_by_name(self, name: str) -> Optional[SourceConfig]:
        for s in self.sources:
            if s.name == name:
                return s
        return None


def load_settings(config_path: str | Path = "config.yaml") -> Settings:
    load_dotenv()
    path = Path(config_path)
    raw: dict[str, Any] = {}
    if path.exists():
        with path.open("r", encoding="utf-8") as fh:
            raw = yaml.safe_load(fh) or {}
    else:
        log.warning("No se encontró %s; usando configuración por defecto.", path)
    settings = Settings.model_validate(raw)
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    return settings


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()
