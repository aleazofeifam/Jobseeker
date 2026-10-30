"""Conectores genéricos: HTML con selectores, enlaces manuales, Playwright opcional
y sonda automática de ATS (`auto`).
"""
from __future__ import annotations

import logging
from typing import Callable, Optional
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from job_search.models import RawJob
from job_search.sources.ats_public import (
    AshbySource, GreenhouseSource, LeverSource, SmartRecruitersSource,
    parse_ashby, parse_greenhouse, parse_lever, parse_smartrecruiters,
)
from job_search.sources.base import BaseSource

log = logging.getLogger(__name__)


# ── HTML genérico (solo cuando no hay API/JSON/RSS) ───────────
class GenericHtmlSource(BaseSource):
    """Extrae listados con selectores CSS definidos en config:

    params:
      url: página de listados
      item_selector: selector de cada tarjeta de vacante
      title_selector: selector del título dentro de la tarjeta
      link_selector: selector del <a> (por defecto el primero de la tarjeta)
      location_selector: opcional
    """

    def fetch(self, max_pages: int = 5) -> list[RawJob]:
        url = self.cfg.params["url"]
        resp = self.http.get(url)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        item_sel = self.cfg.params.get("item_selector", "li, article")
        title_sel = self.cfg.params.get("title_selector")
        link_sel = self.cfg.params.get("link_selector", "a")
        loc_sel = self.cfg.params.get("location_selector")
        jobs: list[RawJob] = []
        for card in soup.select(item_sel):
            link = card.select_one(link_sel)
            if not link or not link.get("href"):
                continue
            title_el = card.select_one(title_sel) if title_sel else link
            title = (title_el.get_text(" ", strip=True) if title_el else "").strip()
            if not title:
                continue
            location = ""
            if loc_sel:
                loc_el = card.select_one(loc_sel)
                location = loc_el.get_text(" ", strip=True) if loc_el else ""
            jobs.append(RawJob(
                title=title,
                application_url=urljoin(url, link["href"]),
                location_text=location,
            ))
        return jobs


# ── Enlace manual (fuentes con anti-bot o tras registro) ──────
class ManualLinkSource(BaseSource):
    """No extrae datos: produce entradas informativas con la URL de búsqueda
    para revisión manual (Wellfound, Toptal, Turing, etc.). Nunca elude
    autenticación ni mecanismos anti-bot."""

    def fetch(self, max_pages: int = 5) -> list[RawJob]:
        links: list[dict[str, str]] = self.cfg.params.get("links", [])
        out: list[RawJob] = []
        for item in links:
            out.append(RawJob(
                title=f"[REVISIÓN MANUAL] {item.get('label', self.cfg.name)}",
                application_url=item["url"],
                location_text=item.get("location", ""),
                description=("Fuente sin API pública o con acceso tras registro. "
                             "Abrir el enlace y revisar manualmente."),
                workplace_hint=item.get("workplace"),
            ))
        return out


# ── Playwright (opcional, último recurso) ─────────────────────
class PlaywrightSource(BaseSource):
    """Para páginas que requieren JavaScript y no ofrecen endpoint estructurado.

    Requiere `pip install playwright && playwright install chromium`.
    Respeta robots.txt y no debe usarse contra sitios con anti-bot explícito.
    """

    def fetch(self, max_pages: int = 5) -> list[RawJob]:
        try:
            from playwright.sync_api import sync_playwright  # import diferido
        except ImportError as exc:
            raise RuntimeError(
                "Playwright no está instalado. Ejecuta: pip install playwright "
                "&& playwright install chromium"
            ) from exc
        url = self.cfg.params["url"]
        if not self.http.allowed(url):
            raise PermissionError(f"robots.txt no permite {url}")
        item_sel = self.cfg.params.get("item_selector", "a[href*='job']")
        jobs: list[RawJob] = []
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            page = browser.new_page(user_agent=self.http.cfg.user_agent)
            page.goto(url, wait_until="networkidle", timeout=45000)
            for el in page.query_selector_all(item_sel):
                href = el.get_attribute("href") or ""
                title = (el.inner_text() or "").strip().split("\n")[0]
                if href and title:
                    jobs.append(RawJob(title=title, application_url=urljoin(url, href)))
            browser.close()
        return jobs


# ── Sonda automática de ATS ───────────────────────────────────
_SLUG_STRIP = str.maketrans("", "", " .,&-_'")


def slug_candidates(name: str, extra: list[str] | None = None) -> list[str]:
    base = name.lower().strip()
    compact = base.translate(_SLUG_STRIP)
    cands = [base.replace(" ", ""), compact, base.replace(" ", "-"),
             base.split(" ")[0]]
    if extra:
        cands = list(extra) + cands
    out: list[str] = []
    for c in cands:
        if c and c not in out:
            out.append(c)
    return out


class AutoSource(BaseSource):
    """Prueba Greenhouse → Lever → Ashby → SmartRecruiters con candidatos de slug.

    Guarda la resolución en la base (via callbacks) para no volver a sondear.
    """

    def __init__(self, cfg, http, cache_get: Optional[Callable] = None,
                 cache_set: Optional[Callable] = None) -> None:
        super().__init__(cfg, http)
        self._cache_get = cache_get or (lambda name: None)
        self._cache_set = cache_set or (lambda name, connector, token: None)

    def _probe(self) -> tuple[str, str]:
        cached = self._cache_get(self.cfg.name)
        if cached:
            return cached
        candidates = slug_candidates(
            self.cfg.employer or self.cfg.name,
            self.cfg.params.get("slug_candidates"),
        )
        probes: list[tuple[str, Callable[[str], bool]]] = [
            ("greenhouse", lambda t: self._ok(
                f"https://boards-api.greenhouse.io/v1/boards/{t}/jobs")),
            ("lever", lambda t: self._ok(
                f"https://api.lever.co/v0/postings/{t}?mode=json", expect_list=True)),
            ("ashby", lambda t: self._ok(
                f"https://api.ashbyhq.com/posting-api/job-board/{t}")),
            ("smartrecruiters", lambda t: self._ok(
                f"https://api.smartrecruiters.com/v1/companies/{t}/postings")),
        ]
        for connector, check in probes:
            for token in candidates:
                try:
                    if check(token):
                        log.info("auto: %s resuelto como %s/%s", self.cfg.name, connector, token)
                        self._cache_set(self.cfg.name, connector, token)
                        return connector, token
                except Exception:
                    continue
        raise RuntimeError(
            f"auto: no se pudo resolver el ATS de '{self.cfg.name}'. "
            f"Candidatos probados: {candidates}. Define connector/params manualmente."
        )

    def _ok(self, url: str, expect_list: bool = False) -> bool:
        resp = self.http.get(url)
        if resp.status_code != 200:
            return False
        try:
            data = resp.json()
        except ValueError:
            return False
        if expect_list:
            return isinstance(data, list)
        return isinstance(data, dict) and ("jobs" in data or "content" in data)

    def fetch(self, max_pages: int = 5) -> list[RawJob]:
        connector, token = self._probe()
        cfg = self.cfg.model_copy(deep=True)
        if connector == "greenhouse":
            cfg.params["board"] = token
            return GreenhouseSource(cfg, self.http).fetch(max_pages)
        if connector == "lever":
            cfg.params["company"] = token
            return LeverSource(cfg, self.http).fetch(max_pages)
        if connector == "ashby":
            cfg.params["board"] = token
            return AshbySource(cfg, self.http).fetch(max_pages)
        cfg.params["company"] = token
        return SmartRecruitersSource(cfg, self.http).fetch(max_pages)


__all__ = [
    "GenericHtmlSource", "ManualLinkSource", "PlaywrightSource", "AutoSource",
    "slug_candidates", "parse_greenhouse", "parse_lever", "parse_ashby",
    "parse_smartrecruiters",
]
