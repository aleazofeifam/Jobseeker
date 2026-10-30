"""Conectores para portales propios de Microsoft y Amazon (endpoints JSON públicos)."""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Optional

from job_search.models import RawJob
from job_search.sources.base import BaseSource, parse_iso_date

log = logging.getLogger(__name__)


# ── Microsoft ─ jobs.careers.microsoft.com ────────────────────
def parse_microsoft(payload: dict[str, Any]) -> list[RawJob]:
    jobs: list[RawJob] = []
    result = payload.get("operationResult", payload)
    items = (result.get("result") or {}).get("jobs") or result.get("jobs") or []
    for j in items:
        try:
            props = j.get("properties") or {}
            locations = props.get("locations") or []
            location = "; ".join(locations) if isinstance(locations, list) else str(locations)
            job_id = str(j.get("jobId", ""))
            jobs.append(RawJob(
                title=(j.get("title") or "").strip(),
                application_url=f"https://jobs.careers.microsoft.com/global/en/job/{job_id}",
                source_job_id=job_id or None,
                location_text=location or props.get("primaryLocation", "") or "",
                description=(props.get("description") or "")[:12000],
                department=props.get("profession") or props.get("discipline"),
                employment_type=props.get("employmentType"),
                workplace_hint=_ms_workplace(props.get("workSiteFlexibility")),
                posted_date=parse_iso_date(j.get("postingDate")),
            ))
        except Exception as exc:
            log.debug("Microsoft: registro descartado (%s)", exc)
    return [j for j in jobs if j.title and j.source_job_id]


def _ms_workplace(flex: Optional[str]) -> Optional[str]:
    if not flex:
        return None
    f = flex.lower()
    if "100%" in f or "remote" in f:
        return "remote"
    if "50%" in f or "hybrid" in f or "up to" in f:
        return "hybrid"
    return "onsite"


class MicrosoftSource(BaseSource):
    BASE = "https://gcsservices.careers.microsoft.com/search/api/v1/search"

    def fetch(self, max_pages: int = 5) -> list[RawJob]:
        locations: list[str] = self.cfg.params.get("locations", ["Costa Rica"])
        queries: list[str] = self.cfg.params.get("queries", [""])
        seen: dict[str, RawJob] = {}
        for lc in locations:
            for q in queries:
                for page in range(1, max_pages + 1):
                    params = {"q": q, "lc": lc, "l": "en_us", "pg": page,
                              "pgSz": 20, "o": "Relevance", "flt": "true"}
                    payload = self.http.get_json(self.BASE, params=params)
                    batch = parse_microsoft(payload)
                    for job in batch:
                        seen[job.application_url] = job
                    if len(batch) < 20:
                        break
        return list(seen.values())


# ── Amazon ─ amazon.jobs ──────────────────────────────────────
def parse_amazon(payload: dict[str, Any]) -> list[RawJob]:
    jobs: list[RawJob] = []
    for j in payload.get("jobs", []):
        try:
            posted = None
            if j.get("posted_date"):
                try:
                    posted = datetime.strptime(j["posted_date"], "%B %d, %Y").date()
                except ValueError:
                    posted = None
            path = j.get("job_path", "")
            jobs.append(RawJob(
                title=(j.get("title") or "").strip(),
                application_url=f"https://www.amazon.jobs{path}" if path else j.get("url_next_step", ""),
                source_job_id=str(j.get("id") or j.get("id_icims") or "") or None,
                location_text=j.get("location") or j.get("normalized_location", "") or "",
                description=(j.get("description") or "")[:12000],
                requirements=(j.get("basic_qualifications") or "")[:6000],
                department=j.get("job_category"),
                employment_type=j.get("job_schedule_type"),
                posted_date=posted,
            ))
        except Exception as exc:
            log.debug("Amazon: registro descartado (%s)", exc)
    return [j for j in jobs if j.title and j.application_url]


class AmazonSource(BaseSource):
    BASE = "https://www.amazon.jobs/en/search.json"

    def fetch(self, max_pages: int = 5) -> list[RawJob]:
        country: str = self.cfg.params.get("country", "CRI")
        queries: list[str] = self.cfg.params.get("queries", [""])
        seen: dict[str, RawJob] = {}
        for q in queries:
            for page in range(max_pages):
                params = {"base_query": q, "country": country,
                          "result_limit": 100, "offset": page * 100, "sort": "recent"}
                payload = self.http.get_json(self.BASE, params=params)
                batch = parse_amazon(payload)
                for job in batch:
                    seen[job.application_url] = job
                if len(batch) < 100:
                    break
        return list(seen.values())
