from __future__ import annotations

import json
from collections.abc import Iterable
from typing import Any

from bs4 import BeautifulSoup


def iter_jsonld_objects(value: Any) -> Iterable[dict[str, Any]]:
    if isinstance(value, dict):
        if "@graph" in value:
            yield from iter_jsonld_objects(value["@graph"])
        yield value
        for child in value.values():
            if isinstance(child, (dict, list)):
                yield from iter_jsonld_objects(child)
    elif isinstance(value, list):
        for item in value:
            yield from iter_jsonld_objects(item)


def extract_jsonld(html: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")
    objects: list[dict[str, Any]] = []
    for tag in soup.select('script[type="application/ld+json"]'):
        raw = tag.string or tag.get_text()
        try:
            parsed = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            continue
        for obj in iter_jsonld_objects(parsed):
            obj_type = obj.get("@type")
            types = obj_type if isinstance(obj_type, list) else [obj_type]
            if "JobPosting" in types:
                objects.append(obj)
    return objects


def get_nested(data: dict[str, Any], *keys: str, default: Any = None) -> Any:
    current: Any = data
    for key in keys:
        if not isinstance(current, dict):
            return default
        current = current.get(key)
    return default if current is None else current
