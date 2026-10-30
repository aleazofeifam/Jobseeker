"""Cliente HTTP con reintentos, backoff exponencial, rate limit por host y robots.txt."""
from __future__ import annotations

import logging
import time
import urllib.robotparser
from typing import Any, Optional
from urllib.parse import urlparse

import httpx

from job_search.settings import HttpConfig

log = logging.getLogger(__name__)


class HttpClient:
    def __init__(self, cfg: HttpConfig) -> None:
        self.cfg = cfg
        self._client = httpx.Client(
            timeout=cfg.timeout_seconds,
            follow_redirects=True,
            headers={"User-Agent": cfg.user_agent, "Accept-Language": "en,es;q=0.9"},
        )
        self._last_request_at: dict[str, float] = {}
        self._robots: dict[str, Optional[urllib.robotparser.RobotFileParser]] = {}

    # ── robots.txt ────────────────────────────────────────────
    def _robots_for(self, host: str, scheme: str) -> Optional[urllib.robotparser.RobotFileParser]:
        if host in self._robots:
            return self._robots[host]
        rp = urllib.robotparser.RobotFileParser()
        try:
            resp = self._client.get(f"{scheme}://{host}/robots.txt")
            if resp.status_code == 200:
                rp.parse(resp.text.splitlines())
                self._robots[host] = rp
            else:
                self._robots[host] = None  # sin robots → permitido
        except httpx.HTTPError:
            self._robots[host] = None  # inaccesible → no bloquear (práctica común)
        return self._robots[host]

    def allowed(self, url: str) -> bool:
        if not self.cfg.respect_robots:
            return True
        p = urlparse(url)
        rp = self._robots_for(p.netloc, p.scheme or "https")
        if rp is None:
            return True
        try:
            return rp.can_fetch(self.cfg.user_agent, url)
        except Exception:
            return True

    # ── rate limit por host ───────────────────────────────────
    def _throttle(self, url: str) -> None:
        host = urlparse(url).netloc
        last = self._last_request_at.get(host, 0.0)
        wait = self.cfg.min_interval_per_host_seconds - (time.monotonic() - last)
        if wait > 0:
            time.sleep(wait)
        self._last_request_at[host] = time.monotonic()

    # ── peticiones con reintentos ─────────────────────────────
    def request(
        self,
        method: str,
        url: str,
        *,
        json: Any = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        if not self.allowed(url):
            raise PermissionError(f"robots.txt no permite acceder a {url}")
        last_exc: Exception | None = None
        for attempt in range(self.cfg.max_retries + 1):
            self._throttle(url)
            try:
                resp = self._client.request(method, url, json=json, params=params, headers=headers)
                if resp.status_code in (429, 500, 502, 503, 504) and attempt < self.cfg.max_retries:
                    raise httpx.HTTPStatusError("retryable", request=resp.request, response=resp)
                return resp
            except (httpx.HTTPError, httpx.HTTPStatusError) as exc:  # red o 5xx/429
                last_exc = exc
                delay = self.cfg.backoff_base_seconds * (2**attempt)
                log.warning("Reintento %s/%s para %s en %.1fs (%s)",
                            attempt + 1, self.cfg.max_retries, url, delay, exc.__class__.__name__)
                time.sleep(delay)
        raise RuntimeError(f"Fallaron todos los reintentos para {url}") from last_exc

    def get(self, url: str, **kw: Any) -> httpx.Response:
        return self.request("GET", url, **kw)

    def post(self, url: str, **kw: Any) -> httpx.Response:
        return self.request("POST", url, **kw)

    def get_json(self, url: str, **kw: Any) -> Any:
        resp = self.get(url, **kw)
        resp.raise_for_status()
        return resp.json()

    def post_json(self, url: str, **kw: Any) -> Any:
        resp = self.post(url, **kw)
        resp.raise_for_status()
        return resp.json()

    def close(self) -> None:
        self._client.close()
