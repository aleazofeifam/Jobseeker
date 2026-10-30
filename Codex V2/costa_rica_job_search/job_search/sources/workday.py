from __future__ import annotations

from urllib.parse import urljoin, urlsplit

from .base import BaseSource
from ..models import JobPosting
from ..normalization import parse_date
from ..text import strip_html


class WorkdaySource(BaseSource):
    def endpoint(self) -> tuple[str, str]:
        if self.source.api_url:
            endpoint = self.source.api_url.rstrip("/")
            base = endpoint.split("/wday/cxs/", 1)[0]
            return endpoint, base
        parts = urlsplit(self.source.url)
        tenant = parts.netloc.split(".")[0]
        site = next((segment for segment in parts.path.split("/") if segment), None)
        if not site:
            raise ValueError(f"Cannot infer Workday site from {self.source.url}; set api_url")
        base = f"{parts.scheme}://{parts.netloc}"
        return f"{base}/wday/cxs/{tenant}/{site}/jobs", base

    async def fetch(self, max_pages: int = 3) -> list[JobPosting]:
        endpoint, base = self.endpoint()
        output: list[JobPosting] = []
        limit = 20
        for page in range(max_pages):
            payload = {
                "appliedFacets": {},
                "limit": limit,
                "offset": page * limit,
                "searchText": "",
            }
            data = await self.context.http.post_json(
                endpoint,
                payload,
                rate_limit_per_second=self.source.rate_limit_per_second,
                headers={"Content-Type": "application/json", **self.source.headers},
            )
            postings = data.get("jobPostings", []) if isinstance(data, dict) else []
            for item in postings:
                external_path = item.get("externalPath")
                canonical = urljoin(base, external_path) if external_path else self.source.url
                output.append(
                    JobPosting(
                        source=self.source.name,
                        source_type=self.source.source_type,
                        employer_name=self.source.employer_name or self.source.name,
                        title=str(item.get("title") or "Untitled role"),
                        location_text=item.get("locationsText") or item.get("location"),
                        posted_date=parse_date(item.get("postedOn")),
                        description=strip_html(" ".join(item.get("bulletFields") or []) if isinstance(item.get("bulletFields"), list) else item.get("bulletFields") or ""),
                        application_url=canonical,
                        canonical_url=canonical,
                        source_job_id=str(item.get("jobReqId") or external_path or "") or None,
                        raw=item,
                    )
                )
            total = int(data.get("total", len(output))) if isinstance(data, dict) else len(output)
            if not postings or len(output) >= total:
                break
        return output
