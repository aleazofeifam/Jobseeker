from pathlib import Path

import yaml
from sqlalchemy.orm import Session

from app.db.models import TargetCompany
from app.pipeline.companies.validation import validate_all as _validate_all
from app.pipeline.companies.validation import validate_slug

DATA_DIR = Path(__file__).resolve().parents[1] / "data"

# Backward-compatible re-exports for scripts and Makefile
validate_all = _validate_all


def load_yaml_companies(path: Path) -> list[dict]:
    if not path.exists():
        return []
    data = yaml.safe_load(path.read_text()) or {}
    if isinstance(data, dict) and "companies" in data:
        items = data["companies"]
    elif isinstance(data, list):
        items = data
    else:
        items = data.get("companies", [])
    normalized = []
    for item in items:
        ats = item.get("ats") or item.get("ats_provider") or ""
        if ats in ("official_careers_page", ""):
            continue
        normalized.append(
            {
                "name": item["name"],
                "ats": ats,
                "slug": item.get("slug", ""),
                "category": (item.get("category") or (item.get("categories") or [None])[0] if item.get("categories") else None),
                "stage": item.get("stage"),
                "region": item.get("region") or (item.get("geo_focus") or [None])[0] if item.get("geo_focus") else None,
                "hires_sales": item.get("hires_sales", False) or item.get("priority") == "high",
                "ats_confidence": item.get("ats_confidence", "low"),
                "notes": item.get("notes") or item.get("eligibility_notes"),
            }
        )
    return normalized


def seed_companies(db: Session) -> int:
    import uuid

    seen: set[tuple[str, str]] = set()
    count = 0
    for filename in ["target_companies.yaml", "target_companies_real_2026_06.yaml"]:
        for item in load_yaml_companies(DATA_DIR / filename):
            key = (item["name"].lower(), item["slug"].lower())
            if key in seen:
                continue
            seen.add(key)
            exists = (
                db.query(TargetCompany)
                .filter(TargetCompany.name == item["name"], TargetCompany.slug == item["slug"])
                .first()
            )
            if exists:
                continue
            db.add(
                TargetCompany(
                    id=uuid.uuid4(),
                    name=item["name"],
                    ats=item["ats"],
                    slug=item["slug"],
                    category=str(item.get("category")) if item.get("category") else None,
                    stage=item.get("stage"),
                    region=str(item.get("region")) if item.get("region") else None,
                    hires_sales=bool(item.get("hires_sales")),
                    ats_confidence=item.get("ats_confidence"),
                    notes=item.get("notes"),
                    verified=False,
                    active=True,
                )
            )
            count += 1
    db.commit()
    return count
