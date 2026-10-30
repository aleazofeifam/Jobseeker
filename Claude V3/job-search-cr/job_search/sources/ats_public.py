"""Conectores para ATS con API pública: Greenhouse, Lever, Ashby, SmartRecruiters.

Cada conector separa `fetch` (red) de `parse_*` (puro) para poder testear el
parseo sin conexión.
"""
from __future__ import annotations

import logging
from typing import Any

from job_search.models import RawJob
from job_search.sources.base import BaseSource, html_to_text, parse_epoch_ms, parse_iso_date

log = logging.getLogger(__name__)


# ── Greenhouse ────────────────────────────────────────────────
def parse_greenhouse(payload: dict[str, Any]) -> list[RawJob]:
    jobs: list[RawJob] = []
    for j in payload.get("jobs", []):
        try:
            jobs.append(RawJob(
                title=j.get("title", "").strip(),
                application_url=j.get("absolute_url", ""),
                source_job_id=str(j.get("id", "")) or None,
                location_text=(j.get("location") or {}).get("name", "") or "",
                description=html_to_text(j.get("content", "")),
                department=", ".join(d.get("name", "") for d in j.get("departments", []) if d) or None,
                posted_date=parse_iso_date(j.get("first_published") or j.get("updated_at")),
            ))
        except Exception as exc:  # registro corrupto: continuar
            log.debug("Greenhouse: registro descartado (%s)", exc)
    return [j for j in jobs if j.title and j.application_url]


class GreenhouseSource(BaseSource):
    """API pública de boards: https://boards-api.greenhouse.io/v1/boards/{board}/jobs"""

    def fetch(self, max_pages: int = 5) -> list[RawJob]:
        board = self.cfg.params["board"]
        url = f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs"
        payload = self.http.get_json(url, params={"content": "true"})
        return parse_greenhouse(payload)


# ── Lever ─────────────────────────────────────────────────────
def parse_lever(payload: list[dict[str, Any]]) -> list[RawJob]:
    jobs: list[RawJob] = []
    for j in payload:
        try:
            cats = j.get("categories") or {}
            desc = j.get("descriptionPlain") or html_to_text(j.get("description", ""))
            extra = "\n".join(
                html_to_text(x.get("content", "")) if isinstance(x, dict) else str(x)
                for x in j.get("lists", [])
            )
            jobs.append(RawJob(
                title=j.get("text", "").strip(),
                application_url=j.get("hostedUrl", ""),
                source_job_id=str(j.get("id", "")) or None,
                location_text=cats.get("location", "") or "",
                description=f"{desc}\n{extra}"[:12000],
                department=cats.get("team") or cats.get("department"),
                employment_type=cats.get("commitment"),
                workplace_hint=j.get("workplaceType"),
                posted_date=parse_epoch_ms(j.get("createdAt")),
            ))
        except Exception as exc:
            log.debug("Lever: registro descartado (%s)", exc)
    return [j for j in jobs if j.title and j.application_url]


class LeverSource(BaseSource):
    """https://api.lever.co/v0/postings/{company}?mode=json"""

    def fetch(self, max_pages: int = 5) -> list[RawJob]:
        company = self.cfg.params["company"]
        url = f"https://api.lever.co/v0/postings/{company}"
        payload = self.http.get_json(url, params={"mode": "json"})
        return parse_lever(payload)


# ── Ashby ─────────────────────────────────────────────────────
def parse_ashby(payload: dict[str, Any]) -> list[RawJob]:
    jobs: list[RawJob] = []
    for j in payload.get("jobs", []):
        try:
            secondary = ", ".join(
                loc.get("location", "") for loc in j.get("secondaryLocations", []) if isinstance(loc, dict)
            )
            location = ", ".join(x for x in [j.get("location", ""), secondary] if x)
            jobs.append(RawJob(
                title=j.get("title", "").strip(),
                application_url=j.get("jobUrl") or j.get("applyUrl", ""),
                source_job_id=str(j.get("id", "")) or None,
                location_text=location,
                description=html_to_text(j.get("descriptionHtml", "")) or j.get("descriptionPlain", ""),
                department=j.get("department") or j.get("team"),
                employment_type=j.get("employmentType"),
                workplace_hint="remote" if j.get("isRemote") else None,
                posted_date=parse_iso_date(j.get("publishedAt")),
            ))
        except Exception as exc:
            log.debug("Ashby: registro descartado (%s)", exc)
    return [j for j in jobs if j.title and j.application_url]


class AshbySource(BaseSource):
    """https://api.ashbyhq.com/posting-api/job-board/{name}"""

    def fetch(self, max_pages: int = 5) -> list[RawJob]:
        board = self.cfg.params["board"]
        url = f"https://api.ashbyhq.com/posting-api/job-board/{board}"
        payload = self.http.get_json(url, params={"includeCompensation": "true"})
        return parse_ashby(payload)


# ── SmartRecruiters ───────────────────────────────────────────
def parse_smartrecruiters(payload: dict[str, Any], company: str) -> list[RawJob]:
    jobs: list[RawJob] = []
    for j in payload.get("content", []):
        try:
            loc = j.get("location") or {}
            parts = [loc.get("city", ""), loc.get("region", ""), loc.get("country", "")]
            location = ", ".join(p for p in parts if p)
            if loc.get("remote"):
                location = f"Remote, {location}" if location else "Remote"
            job_id = str(j.get("id", ""))
            jobs.append(RawJob(
                title=j.get("name", "").strip(),
                application_url=f"https://jobs.smartrecruiters.com/{company}/{job_id}",
                source_job_id=job_id or None,
                location_text=location,
                department=(j.get("department") or {}).get("label"),
                posted_date=parse_iso_date(j.get("releasedDate")),
            ))
        except Exception as exc:
            log.debug("SmartRecruiters: registro descartado (%s)", exc)
    return [j for j in jobs if j.title and j.application_url]


class SmartRecruitersSource(BaseSource):
    """https://api.smartrecruiters.com/v1/companies/{company}/postings (paginada)."""

    def fetch(self, max_pages: int = 5) -> list[RawJob]:
        company = self.cfg.params["company"]
        base = f"https://api.smartrecruiters.com/v1/companies/{company}/postings"
        jobs: list[RawJob] = []
        offset, page_size = 0, 100
        for _ in range(max_pages):
            payload = self.http.get_json(base, params={"limit": page_size, "offset": offset})
            batch = parse_smartrecruiters(payload, company)
            jobs.extend(batch)
            offset += page_size
            if offset >= int(payload.get("totalFound", 0)) or not batch:
                break
        return jobs
