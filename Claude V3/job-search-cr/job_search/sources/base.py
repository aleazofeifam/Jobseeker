"""Clase base para conectores de fuentes."""
from __future__ import annotations

import logging
import re
from abc import ABC, abstractmethod
from datetime import date, datetime, timezone
from typing import Optional

from bs4 import BeautifulSoup

from job_search.http import HttpClient
from job_search.models import RawJob
from job_search.settings import SourceConfig

log = logging.getLogger(__name__)


def html_to_text(html: str, limit: int = 12000) -> str:
    if not html:
        return ""
    soup = BeautifulSoup(html, "html.parser")
    for br in soup.find_all(["br", "p", "li", "div", "h1", "h2", "h3"]):
        br.append("\n")
    text = soup.get_text(separator=" ")
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\s*\n\s*", "\n", text).strip()[:limit]


def parse_iso_date(value: object) -> Optional[date]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).date()
    except ValueError:
        return None


def parse_epoch_ms(value: object) -> Optional[date]:
    try:
        return datetime.fromtimestamp(int(value) / 1000, tz=timezone.utc).date()
    except (TypeError, ValueError, OSError):
        return None


class BaseSource(ABC):
    """Un conector devuelve RawJobs; el pipeline enriquece, puntúa y persiste."""

    def __init__(self, cfg: SourceConfig, http: HttpClient) -> None:
        self.cfg = cfg
        self.http = http

    @property
    def name(self) -> str:
        return self.cfg.name

    @abstractmethod
    def fetch(self, max_pages: int = 5) -> list[RawJob]:
        """Descarga y parsea vacantes. Debe lanzar excepción si la fuente falla."""

    # filtrado temprano por palabras clave para fuentes de alto volumen
    @staticmethod
    def title_matches_keywords(title: str, keywords: list[str]) -> bool:
        if not keywords:
            return True
        t = title.lower()
        return any(k.lower() in t for k in keywords)
