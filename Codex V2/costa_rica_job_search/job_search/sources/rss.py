from __future__ import annotations

import xml.etree.ElementTree as ET

from .base import BaseSource
from ..models import JobPosting, WorkplaceType
from ..normalization import parse_date
from ..text import strip_html


class RssSource(BaseSource):
    async def fetch(self, max_pages: int = 3) -> list[JobPosting]:
        endpoint = self.source.api_url or self.source.url
        xml_text = await self.context.http.get_text(
            endpoint,
            rate_limit_per_second=self.source.rate_limit_per_second,
            check_robots=True,
        )
        root = ET.fromstring(xml_text)
        output: list[JobPosting] = []
        for item in root.findall(".//item"):
            title = item.findtext("title") or "Untitled role"
            link = item.findtext("link") or self.source.url
            description = strip_html(item.findtext("description") or "")
            company = None
            if ":" in title:
                company, title = [part.strip() for part in title.split(":", 1)]
            output.append(
                JobPosting(
                    source=self.source.name,
                    source_type=self.source.source_type,
                    employer_name=company or self.source.employer_name,
                    title=title,
                    workplace_type=WorkplaceType.REMOTE,
                    location_text="Remote",
                    description=description,
                    posted_date=parse_date(item.findtext("pubDate")),
                    application_url=link,
                    canonical_url=link,
                    source_job_id=item.findtext("guid") or link,
                )
            )
        return output
