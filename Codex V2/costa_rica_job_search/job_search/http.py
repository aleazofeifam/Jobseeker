from __future__ import annotations

import asyncio
import logging
import random
import time
from collections import defaultdict
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
from typing import Any

import httpx

from .config import AppConfig

logger = logging.getLogger(__name__)


class HttpError(RuntimeError):
    pass


class AsyncHttpClient:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        timeout = httpx.Timeout(
            config.http.timeout_seconds,
            connect=config.http.connect_timeout_seconds,
        )
        self._client = httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=True,
            headers={"User-Agent": config.http.user_agent, "Accept-Language": "en-US,en;q=0.8,es;q=0.6"},
        )
        self._locks: dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)
        self._last_request: dict[str, float] = defaultdict(float)
        self._robots: dict[str, RobotFileParser | None] = {}

    async def __aenter__(self) -> "AsyncHttpClient":
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.close()

    async def close(self) -> None:
        await self._client.aclose()

    async def _respect_rate_limit(self, url: str, rate_limit_per_second: float) -> None:
        if rate_limit_per_second <= 0:
            return
        host = urlsplit(url).netloc
        interval = 1.0 / rate_limit_per_second
        async with self._locks[host]:
            elapsed = time.monotonic() - self._last_request[host]
            if elapsed < interval:
                await asyncio.sleep(interval - elapsed)
            self._last_request[host] = time.monotonic()

    async def allowed_by_robots(self, url: str) -> bool:
        if not self.config.http.respect_robots_txt:
            return True
        parts = urlsplit(url)
        root = f"{parts.scheme}://{parts.netloc}"
        if root not in self._robots:
            parser = RobotFileParser()
            robots_url = f"{root}/robots.txt"
            parser.set_url(robots_url)
            try:
                response = await self._client.get(robots_url)
                if response.status_code >= 400:
                    self._robots[root] = None
                else:
                    parser.parse(response.text.splitlines())
                    self._robots[root] = parser
            except httpx.HTTPError:
                self._robots[root] = None
        cached_parser = self._robots[root]
        return True if cached_parser is None else cached_parser.can_fetch(self.config.http.user_agent, url)

    async def request(
        self,
        method: str,
        url: str,
        *,
        rate_limit_per_second: float = 0.5,
        check_robots: bool = False,
        **kwargs: Any,
    ) -> httpx.Response:
        if check_robots and not await self.allowed_by_robots(url):
            raise HttpError(f"robots.txt does not allow fetching {url}")

        retries = self.config.http.retries
        last_error: Exception | None = None
        for attempt in range(retries + 1):
            await self._respect_rate_limit(url, rate_limit_per_second)
            try:
                response = await self._client.request(method, url, **kwargs)
                if response.status_code in {429, 500, 502, 503, 504}:
                    retry_after = response.headers.get("Retry-After")
                    if attempt < retries:
                        delay = float(retry_after) if retry_after and retry_after.isdigit() else self.config.http.backoff_base_seconds * (2**attempt)
                        await asyncio.sleep(delay + random.uniform(0, 0.3))
                        continue
                response.raise_for_status()
                return response
            except (httpx.HTTPError, ValueError) as exc:
                last_error = exc
                if attempt >= retries:
                    break
                delay = self.config.http.backoff_base_seconds * (2**attempt)
                await asyncio.sleep(delay + random.uniform(0, 0.3))
        raise HttpError(f"Request failed after retries: {method} {url}: {last_error}")

    async def get_text(self, url: str, **kwargs: Any) -> str:
        response = await self.request("GET", url, **kwargs)
        return response.text

    async def get_json(self, url: str, **kwargs: Any) -> object:
        response = await self.request("GET", url, **kwargs)
        return response.json()

    async def post_json(self, url: str, payload: object, **kwargs: Any) -> object:
        response = await self.request("POST", url, json=payload, **kwargs)
        return response.json()
