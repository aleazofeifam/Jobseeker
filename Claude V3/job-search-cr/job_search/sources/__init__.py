"""Registro de conectores: mapea `connector:` del config a su clase."""
from __future__ import annotations

from typing import Callable, Optional

from job_search.http import HttpClient
from job_search.settings import SourceConfig
from job_search.sources.ats_public import (
    AshbySource, GreenhouseSource, LeverSource, SmartRecruitersSource,
)
from job_search.sources.base import BaseSource
from job_search.sources.bigtech import AmazonSource, MicrosoftSource
from job_search.sources.boards import HimalayasSource, RemoteOkSource, WeWorkRemotelySource
from job_search.sources.generic import (
    AutoSource, GenericHtmlSource, ManualLinkSource, PlaywrightSource,
)
from job_search.sources.workday import WorkdaySource

REGISTRY: dict[str, type[BaseSource]] = {
    "greenhouse": GreenhouseSource,
    "lever": LeverSource,
    "ashby": AshbySource,
    "smartrecruiters": SmartRecruitersSource,
    "workday": WorkdaySource,
    "microsoft": MicrosoftSource,
    "amazon": AmazonSource,
    "remoteok": RemoteOkSource,
    "weworkremotely": WeWorkRemotelySource,
    "himalayas": HimalayasSource,
    "generic_html": GenericHtmlSource,
    "manual_link": ManualLinkSource,
    "playwright": PlaywrightSource,
}


def build_source(
    cfg: SourceConfig,
    http: HttpClient,
    ats_cache_get: Optional[Callable] = None,
    ats_cache_set: Optional[Callable] = None,
) -> BaseSource:
    if cfg.connector == "auto":
        return AutoSource(cfg, http, ats_cache_get, ats_cache_set)
    cls = REGISTRY.get(cfg.connector)
    if cls is None:
        raise ValueError(
            f"Conector desconocido '{cfg.connector}' en la fuente '{cfg.name}'. "
            f"Válidos: auto, {', '.join(sorted(REGISTRY))}"
        )
    return cls(cfg, http)
