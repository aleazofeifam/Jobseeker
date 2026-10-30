from __future__ import annotations

from .base import BaseSource
from .common import extract_jsonld
from ..models import JobPosting
from ..normalization import parse_date
from ..text import strip_html


class PlaywrightJsonLdSource(BaseSource):
    async def fetch(self, max_pages: int = 3) -> list[JobPosting]:
        try:
            from playwright.async_api import async_playwright
        except ImportError as exc:
            raise RuntimeError("Install the optional 'browser' dependency and run 'playwright install chromium'") from exc
        if not await self.context.http.allowed_by_robots(self.source.url):
            raise RuntimeError(f"robots.txt does not allow rendering {self.source.url}")
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(headless=True)
            page = await browser.new_page(user_agent=self.context.app_config.http.user_agent)
            await page.goto(self.source.url, wait_until="networkidle", timeout=int(self.context.app_config.http.timeout_seconds * 1000))
            html = await page.content()
            await browser.close()
        output: list[JobPosting] = []
        for item in extract_jsonld(html):
            url = str(item.get("url") or self.source.url)
            organization = item.get("hiringOrganization") or {}
            output.append(
                JobPosting(
                    source=self.source.name,
                    source_type=self.source.source_type,
                    employer_name=(organization.get("name") if isinstance(organization, dict) else None) or self.source.employer_name,
                    title=str(item.get("title") or "Untitled role"),
                    description=strip_html(item.get("description")),
                    posted_date=parse_date(item.get("datePosted")),
                    closing_date=parse_date(item.get("validThrough")),
                    application_url=url,
                    canonical_url=url,
                    source_job_id=str((item.get("identifier") or {}).get("value")) if isinstance(item.get("identifier"), dict) else None,
                    raw=item,
                )
            )
        return output
