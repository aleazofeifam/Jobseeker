from __future__ import annotations

import re
from urllib.parse import urlsplit

from ..config import SourceConfig
from ..http import AsyncHttpClient
from .ashby import AshbySource
from .base import BaseSource, SourceContext
from .greenhouse import GreenhouseSource
from .jsonld import JsonLdSource
from .lever import LeverSource
from .playwright_source import PlaywrightJsonLdSource
from .remoteok import RemoteOkSource
from .rss import RssSource
from .smartrecruiters import SmartRecruitersSource
from .workday import WorkdaySource

ADAPTERS: dict[str, type[BaseSource]] = {
    "greenhouse": GreenhouseSource,
    "lever": LeverSource,
    "ashby": AshbySource,
    "smartrecruiters": SmartRecruitersSource,
    "workday": WorkdaySource,
    "jsonld": JsonLdSource,
    "remoteok": RemoteOkSource,
    "rss": RssSource,
    "playwright": PlaywrightJsonLdSource,
}


async def detect_source_config(source: SourceConfig, http: AsyncHttpClient) -> SourceConfig:
    if source.ats != "auto":
        return source
    host = urlsplit(source.url).netloc.lower()
    if "myworkdayjobs.com" in host:
        return source.model_copy(update={"ats": "workday"})
    if "remoteok.com" in host:
        return source.model_copy(update={"ats": "remoteok", "api_url": source.api_url or "https://remoteok.com/api"})
    if source.url.endswith(".rss") or source.url.endswith(".xml"):
        return source.model_copy(update={"ats": "rss"})

    html = await http.get_text(
        source.url,
        rate_limit_per_second=source.rate_limit_per_second,
        check_robots=True,
        headers=source.headers,
    )
    patterns: list[tuple[str, str, str]] = [
        ("greenhouse", r"(?:boards|job-boards)\.greenhouse\.io/(?:embed/job_board\?for=)?([A-Za-z0-9_-]+)", "board_token"),
        ("lever", r"jobs\.lever\.co/([A-Za-z0-9_-]+)", "board_token"),
        ("ashby", r"jobs\.ashbyhq\.com/([A-Za-z0-9_-]+)", "board_token"),
        ("smartrecruiters", r"(?:jobs|careers)\.smartrecruiters\.com/([A-Za-z0-9_-]+)", "company_id"),
    ]
    for ats, pattern, field in patterns:
        match = re.search(pattern, html, flags=re.IGNORECASE)
        if match:
            return source.model_copy(update={"ats": ats, field: match.group(1)})

    workday_match = re.search(r"https://([^\"']+\.myworkdayjobs\.com)/([^\"'/?#]+)", html, flags=re.IGNORECASE)
    if workday_match:
        return source.model_copy(update={"ats": "workday", "url": f"https://{workday_match.group(1)}/{workday_match.group(2)}"})

    return source.model_copy(update={"ats": "playwright" if source.use_playwright else "jsonld"})


async def build_source(context: SourceContext) -> BaseSource:
    detected = await detect_source_config(context.source, context.http)
    adapter = ADAPTERS.get(detected.ats)
    if not adapter:
        raise ValueError(f"Unsupported ATS adapter: {detected.ats}")
    return adapter(SourceContext(source=detected, app_config=context.app_config, http=context.http))
