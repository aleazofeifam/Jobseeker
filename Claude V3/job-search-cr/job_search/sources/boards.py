"""Portales remotos complementarios: RemoteOK (API), WeWorkRemotely (RSS), Himalayas."""
from __future__ import annotations

import logging
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any

from job_search.models import RawJob
from job_search.sources.base import BaseSource, html_to_text, parse_iso_date

log = logging.getLogger(__name__)


# ── RemoteOK ──────────────────────────────────────────────────
def parse_remoteok(payload: list[Any]) -> list[RawJob]:
    jobs: list[RawJob] = []
    for j in payload:
        if not isinstance(j, dict) or "position" not in j:
            continue  # el primer elemento es el aviso legal
        try:
            posted = parse_iso_date(j.get("date"))
            jobs.append(RawJob(
                title=(j.get("position") or "").strip(),
                application_url=j.get("url", "") or j.get("apply_url", ""),
                source_job_id=str(j.get("id", "")) or None,
                location_text=j.get("location", "") or "Remote",
                description=html_to_text(j.get("description", "")),
                employer_name=j.get("company"),
                workplace_hint="remote",
                posted_date=posted,
                salary_min=float(j["salary_min"]) if j.get("salary_min") else None,
                salary_max=float(j["salary_max"]) if j.get("salary_max") else None,
                salary_currency="USD" if j.get("salary_min") else None,
            ))
        except Exception as exc:
            log.debug("RemoteOK: registro descartado (%s)", exc)
    return [j for j in jobs if j.title and j.application_url]


class RemoteOkSource(BaseSource):
    def fetch(self, max_pages: int = 5) -> list[RawJob]:
        payload = self.http.get_json("https://remoteok.com/api")
        keywords = self.cfg.params.get("title_keywords", [])
        jobs = parse_remoteok(payload)
        return [j for j in jobs if self.title_matches_keywords(j.title, keywords)]


# ── WeWorkRemotely (RSS) ──────────────────────────────────────
def parse_wwr_rss(xml_text: str) -> list[RawJob]:
    jobs: list[RawJob] = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        log.warning("WWR: RSS inválido (%s)", exc)
        return jobs
    for item in root.iter("item"):
        try:
            raw_title = (item.findtext("title") or "").strip()
            employer, _, title = raw_title.partition(":")
            if not title:
                employer, title = None, raw_title
            region = item.findtext("region") or ""
            pub = item.findtext("pubDate")
            posted = None
            if pub:
                try:
                    posted = parsedate_to_datetime(pub).date()
                except (TypeError, ValueError):
                    posted = None
            jobs.append(RawJob(
                title=title.strip(),
                application_url=(item.findtext("link") or "").strip(),
                location_text=region or "Remote",
                description=html_to_text(item.findtext("description") or ""),
                employer_name=(employer or "").strip() or None,
                workplace_hint="remote",
                remote_region_hint=region or None,
                posted_date=posted,
            ))
        except Exception as exc:
            log.debug("WWR: item descartado (%s)", exc)
    return [j for j in jobs if j.title and j.application_url]


class WeWorkRemotelySource(BaseSource):
    def fetch(self, max_pages: int = 5) -> list[RawJob]:
        feeds: list[str] = self.cfg.params.get("feeds", [
            "https://weworkremotely.com/categories/remote-sales-and-marketing-jobs.rss",
        ])
        jobs: list[RawJob] = []
        for feed in feeds:
            resp = self.http.get(feed)
            resp.raise_for_status()
            jobs.extend(parse_wwr_rss(resp.text))
        return jobs


# ── Himalayas (experimental) ──────────────────────────────────
def parse_himalayas(payload: dict[str, Any]) -> list[RawJob]:
    jobs: list[RawJob] = []
    for j in payload.get("jobs", []):
        try:
            restrictions = j.get("locationRestrictions") or []
            if isinstance(restrictions, list):
                restrictions = ", ".join(str(r) for r in restrictions)
            jobs.append(RawJob(
                title=(j.get("title") or "").strip(),
                application_url=j.get("applicationLink") or j.get("guid", "") or "",
                location_text=str(restrictions) or "Remote",
                description=html_to_text(j.get("description", ""))[:12000],
                employer_name=j.get("companyName"),
                workplace_hint="remote",
                remote_region_hint=str(restrictions) or None,
                posted_date=parse_iso_date(j.get("pubDate")) or _epoch(j.get("pubDate")),
            ))
        except Exception as exc:
            log.debug("Himalayas: registro descartado (%s)", exc)
    return [j for j in jobs if j.title and j.application_url]


def _epoch(value: Any):
    try:
        return datetime.fromtimestamp(int(value), tz=timezone.utc).date()
    except (TypeError, ValueError, OSError):
        return None


class HimalayasSource(BaseSource):
    """API pública documentada en himalayas.app/api. El esquema puede cambiar."""

    def fetch(self, max_pages: int = 5) -> list[RawJob]:
        keywords = self.cfg.params.get("title_keywords", [])
        payload = self.http.get_json("https://himalayas.app/jobs/api", params={"limit": 100})
        jobs = parse_himalayas(payload)
        return [j for j in jobs if self.title_matches_keywords(j.title, keywords)]
