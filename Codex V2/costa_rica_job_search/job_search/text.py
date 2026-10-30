from __future__ import annotations

import html
import re
import unicodedata
from collections.abc import Iterable
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from bs4 import BeautifulSoup

TRACKING_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "gh_src",
    "lever-source",
    "source",
    "ref",
}


def fold_text(value: str | None) -> str:
    if not value:
        return ""
    normalized = unicodedata.normalize("NFKD", value)
    ascii_text = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", ascii_text).strip().lower()


def strip_html(value: str | None) -> str:
    if not value:
        return ""
    soup = BeautifulSoup(html.unescape(value), "html.parser")
    return re.sub(r"\s+", " ", soup.get_text(" ", strip=True)).strip()


def normalize_title(title: str) -> str:
    text = fold_text(title)
    text = re.sub(r"\b(sr\.?|senior)\b", "senior", text)
    text = re.sub(r"\b(jr\.?|junior)\b", "junior", text)
    text = re.sub(r"\b(latam|latin america|americas|costa rica|remote|hybrid)\b", "", text)
    text = re.sub(r"[^a-z0-9+&/ ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def normalize_company(company: str | None) -> str:
    text = fold_text(company)
    text = re.sub(r"\b(inc|llc|ltd|limited|corp|corporation|s\.a\.|sa|srl|gmbh)\b", "", text)
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def canonicalize_url(url: str) -> str:
    parts = urlsplit(url)
    filtered = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k.lower() not in TRACKING_PARAMS]
    path = re.sub(r"/{2,}", "/", parts.path).rstrip("/") or "/"
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, urlencode(filtered), ""))


def contains_any(text: str, phrases: Iterable[str]) -> bool:
    folded = fold_text(text)
    return any(fold_text(phrase) in folded for phrase in phrases)


def extract_languages(text: str) -> list[str]:
    folded = fold_text(text)
    languages: list[str] = []
    patterns = {
        "English": ["english", "ingles"],
        "Spanish": ["spanish", "espanol"],
        "Portuguese": ["portuguese", "portugues"],
        "French": ["french", "frances"],
    }
    for language, variants in patterns.items():
        if any(variant in folded for variant in variants):
            languages.append(language)
    return languages


def extract_technologies(text: str, configured_keywords: Iterable[str]) -> list[str]:
    folded = fold_text(text)
    found = {keyword for keyword in configured_keywords if fold_text(keyword) in folded}
    return sorted(found, key=str.lower)
