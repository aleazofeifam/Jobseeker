from __future__ import annotations

from typing import Any
from urllib.parse import urljoin

from .base import BaseSource
from .common import extract_jsonld
from ..models import JobPosting, WorkplaceType
from ..normalization import parse_date
from ..text import strip_html


def _location(value: Any) -> tuple[str | None, str | None, str | None]:
    if isinstance(value, list):
        values = [_location(item) for item in value]
        text = "; ".join(filter(None, [item[0] for item in values])) or None
        country = next((item[1] for item in values if item[1]), None)
        city = next((item[2] for item in values if item[2]), None)
        return text, country, city
    if not isinstance(value, dict):
        return str(value) if value else None, None, None
    address = value.get("address") or {}
    if isinstance(address, str):
        return address, None, None
    if isinstance(address, dict):
        city = address.get("addressLocality")
        region = address.get("addressRegion")
        country_value = address.get("addressCountry")
        if isinstance(country_value, dict):
            country_value = country_value.get("name")
        text = ", ".join(str(x) for x in [city, region, country_value] if x)
        return text or value.get("name"), str(country_value) if country_value else None, str(city) if city else None
    return value.get("name"), None, None


class JsonLdSource(BaseSource):
    async def fetch(self, max_pages: int = 3) -> list[JobPosting]:
        html = await self.context.http.get_text(
            self.source.url,
            rate_limit_per_second=self.source.rate_limit_per_second,
            check_robots=True,
            headers=self.source.headers,
        )
        objects = extract_jsonld(html)
        output: list[JobPosting] = []
        for item in objects:
            location_text, country, city = _location(item.get("jobLocation"))
            remote = item.get("jobLocationType") == "TELECOMMUTE"
            applicant_locations = item.get("applicantLocationRequirements")
            if applicant_locations:
                applicant_text, _, _ = _location(applicant_locations)
                location_text = ", ".join(filter(None, [location_text, applicant_text]))
            organization = item.get("hiringOrganization") or {}
            employer = organization.get("name") if isinstance(organization, dict) else None
            identifier = item.get("identifier")
            if isinstance(identifier, dict):
                identifier = identifier.get("value")
            url = str(item.get("url") or self.source.url)
            output.append(
                JobPosting(
                    source=self.source.name,
                    source_type=self.source.source_type,
                    employer_name=employer or self.source.employer_name or self.source.name,
                    title=str(item.get("title") or "Untitled role"),
                    employment_type=str(item.get("employmentType")) if item.get("employmentType") else None,
                    workplace_type=WorkplaceType.REMOTE if remote else WorkplaceType.UNKNOWN,
                    country=country,
                    city=city,
                    location_text=location_text,
                    description=strip_html(item.get("description")),
                    requirements=strip_html(item.get("qualifications") or item.get("skills")),
                    posted_date=parse_date(item.get("datePosted")),
                    closing_date=parse_date(item.get("validThrough")),
                    application_url=urljoin(self.source.url, url),
                    canonical_url=urljoin(self.source.url, url),
                    source_job_id=str(identifier) if identifier else None,
                    raw=item,
                )
            )
        return output
