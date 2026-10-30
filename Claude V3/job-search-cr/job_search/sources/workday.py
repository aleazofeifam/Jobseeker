"""Conector para portales Workday (endpoint JSON CXS de sitios *.myworkdayjobs.com).

Patrón: POST https://{host}/wday/cxs/{tenant}/{site}/jobs
        body {"appliedFacets": {}, "limit": 20, "offset": N, "searchText": "..."}
"""
from __future__ import annotations

import logging
import re
from datetime import date, timedelta
from typing import Any, Optional

from job_search.models import RawJob
from job_search.sources.base import BaseSource

log = logging.getLogger(__name__)

_REL = re.compile(r"posted\s+(today|yesterday|(\d+)\+?\s+days?\s+ago|30\+\s+days\s+ago)", re.I)


def parse_workday_posted(text: str, today: Optional[date] = None) -> Optional[date]:
    today = today or date.today()
    m = _REL.search(text or "")
    if not m:
        return None
    token = m.group(1).lower()
    if token == "today":
        return today
    if token == "yesterday":
        return today - timedelta(days=1)
    if token.startswith("30+"):
        return today - timedelta(days=31)
    if m.group(2):
        return today - timedelta(days=int(m.group(2)))
    return None


def parse_workday(payload: dict[str, Any], host: str, site: str) -> list[RawJob]:
    jobs: list[RawJob] = []
    for j in payload.get("jobPostings", []):
        try:
            path = j.get("externalPath", "")
            if not path:
                continue
            jobs.append(RawJob(
                title=(j.get("title") or "").strip(),
                application_url=f"https://{host}/en-US/{site}{path}",
                source_job_id=(j.get("bulletFields") or [None])[0],
                location_text=j.get("locationsText", "") or "",
                posted_date=parse_workday_posted(j.get("postedOn", "")),
            ))
        except Exception as exc:
            log.debug("Workday: registro descartado (%s)", exc)
    return [j for j in jobs if j.title and j.application_url]


class WorkdaySource(BaseSource):
    def fetch(self, max_pages: int = 5) -> list[RawJob]:
        host: str = self.cfg.params["host"]          # p. ej. redhat.wd5.myworkdayjobs.com
        tenant: str = self.cfg.params["tenant"]      # p. ej. redhat
        site: str = self.cfg.params["site"]          # p. ej. jobs
        queries: list[str] = self.cfg.params.get("queries", [""])
        limit = 20
        url = f"https://{host}/wday/cxs/{tenant}/{site}/jobs"
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        seen: dict[str, RawJob] = {}
        for q in queries:
            for page in range(max_pages):
                body = {"appliedFacets": {}, "limit": limit, "offset": page * limit,
                        "searchText": q}
                payload = self.http.post_json(url, json=body, headers=headers)
                batch = parse_workday(payload, host, site)
                for job in batch:
                    seen[job.application_url] = job
                total = int(payload.get("total", 0))
                if (page + 1) * limit >= total or not batch:
                    break
        return list(seen.values())
