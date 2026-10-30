from __future__ import annotations

from .base import BaseSource
from ..models import JobPosting
from ..normalization import parse_date
from ..text import strip_html


class LeverSource(BaseSource):
    async def fetch(self, max_pages: int = 3) -> list[JobPosting]:
        token = self.source.board_token
        if not token:
            raise ValueError(f"Lever source {self.source.name} requires board_token")
        endpoints = [
            self.source.api_url,
            f"https://api.lever.co/v0/postings/{token}?mode=json",
            f"https://postings-api.lever.co/v0/postings/{token}?mode=json",
        ]
        payload = None
        error: Exception | None = None
        for endpoint in [item for item in endpoints if item]:
            try:
                payload = await self.context.http.get_json(
                    endpoint,
                    rate_limit_per_second=self.source.rate_limit_per_second,
                )
                break
            except Exception as exc:  # adapter fallback must continue
                error = exc
        if payload is None:
            raise RuntimeError(f"Lever endpoints failed for {self.source.name}: {error}")
        output: list[JobPosting] = []
        for item in payload if isinstance(payload, list) else []:
            categories = item.get("categories") or {}
            lists = item.get("lists") or []
            list_text = " ".join(
                f"{entry.get('text', '')} {strip_html(entry.get('content'))}"
                for entry in lists if isinstance(entry, dict)
            )
            description = " ".join(
                filter(None, [
                    strip_html(item.get("descriptionPlain") or item.get("description")),
                    list_text,
                    strip_html(item.get("additionalPlain") or item.get("additional")),
                ])
            )
            output.append(
                JobPosting(
                    source=self.source.name,
                    source_type=self.source.source_type,
                    employer_name=self.source.employer_name or token,
                    title=str(item.get("text") or "Untitled role"),
                    department=categories.get("team") or categories.get("department"),
                    employment_type=categories.get("commitment"),
                    location_text=categories.get("location") or ", ".join(item.get("workplaceType", []) if isinstance(item.get("workplaceType"), list) else []),
                    description=description,
                    posted_date=parse_date(item.get("createdAt")),
                    application_url=str(item.get("applyUrl") or item.get("hostedUrl") or self.source.url),
                    canonical_url=str(item.get("hostedUrl") or item.get("applyUrl") or self.source.url),
                    source_job_id=str(item.get("id")) if item.get("id") else None,
                    raw=item,
                )
            )
        return output
