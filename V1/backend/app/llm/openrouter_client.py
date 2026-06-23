"""Minimal OpenRouter chat client used by the Career Ops skills.

All generative skills (evaluate, triage, tailor-resume, research, outreach,
compare, apply-assist) route through here. Embeddings stay local; only chat
completions use OpenRouter.
"""

from __future__ import annotations

import json
import re

import httpx

from app.config import get_settings

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


class LLMNotConfigured(RuntimeError):
    """Raised when an LLM call is attempted without OPENROUTER_API_KEY."""


class LLMError(RuntimeError):
    """Raised when OpenRouter returns an error or an unparseable response."""


def is_configured() -> bool:
    return bool(get_settings().openrouter_api_key)


def _headers() -> dict[str, str]:
    settings = get_settings()
    if not settings.openrouter_api_key:
        raise LLMNotConfigured(
            "OPENROUTER_API_KEY no está configurada. Añádela en .env para usar las skills de Career Ops."
        )
    return {
        "Authorization": f"Bearer {settings.openrouter_api_key}",
        "Content-Type": "application/json",
        # OpenRouter ranking headers (optional but recommended).
        "HTTP-Referer": settings.backend_url,
        "X-Title": "Job Search CRM - Career Ops",
    }


def complete(
    system: str,
    user: str,
    *,
    model: str | None = None,
    temperature: float = 0.4,
    max_tokens: int = 4000,
    timeout: float = 120.0,
) -> str:
    """Run a single-turn chat completion and return the text content."""
    settings = get_settings()
    payload = {
        "model": model or settings.openrouter_chat_model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(OPENROUTER_URL, headers=_headers(), json=payload)
    except httpx.HTTPError as exc:
        raise LLMError(f"Error de red llamando a OpenRouter: {exc}") from exc

    if resp.status_code >= 400:
        raise LLMError(f"OpenRouter HTTP {resp.status_code}: {resp.text[:500]}")

    data = resp.json()
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError) as exc:
        raise LLMError(f"Respuesta inesperada de OpenRouter: {data}") from exc


def _strip_code_fence(text: str) -> str:
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    if fenced:
        return fenced.group(1).strip()
    return text.strip()


def complete_json(
    system: str,
    user: str,
    *,
    model: str | None = None,
    temperature: float = 0.2,
    max_tokens: int = 4000,
) -> dict:
    """Run a completion and parse the result as JSON.

    The system prompt should instruct the model to return JSON only. We strip
    code fences and attempt a best-effort extraction of the first JSON object.
    """
    raw = complete(
        system + "\n\nResponde ÚNICAMENTE con JSON válido, sin texto adicional.",
        user,
        model=model,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    candidate = _strip_code_fence(raw)
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", candidate, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError as exc:
                raise LLMError(f"No se pudo parsear JSON del modelo: {exc}\nRespuesta: {raw[:500]}") from exc
        raise LLMError(f"El modelo no devolvió JSON válido.\nRespuesta: {raw[:500]}")
