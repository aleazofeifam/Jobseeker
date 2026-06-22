"""Canonical company identity resolution via aliases.

"Anthropic", "Anthropic PBC" and "Anthropic, Inc." should resolve to the same
CompanyMemory record. We normalize, strip common legal suffixes, and fall back
to alias matching.
"""
import re

from sqlalchemy.orm import Session

from app.db.models import CompanyMemory
from app.utils.fingerprint import normalize_text

LEGAL_SUFFIXES = [
    "inc",
    "incorporated",
    "llc",
    "ltd",
    "limited",
    "corp",
    "corporation",
    "pbc",
    "gmbh",
    "co",
    "company",
    "sa",
    "ag",
    "bv",
    "plc",
]


def canonical_company_key(name: str) -> str:
    norm = normalize_text(name)
    tokens = [t for t in norm.split() if t not in LEGAL_SUFFIXES]
    return " ".join(tokens) if tokens else norm


def resolve_company_memory(db: Session, name: str) -> CompanyMemory | None:
    key = canonical_company_key(name)
    norm = normalize_text(name)
    # exact canonical match
    memory = (
        db.query(CompanyMemory)
        .filter(CompanyMemory.canonical_company_name.in_([key, norm]))
        .first()
    )
    if memory:
        return memory
    # alias match: scan (single-user scale, fine to iterate)
    for candidate in db.query(CompanyMemory).all():
        aliases = [canonical_company_key(a) for a in (candidate.aliases or [])]
        if key in aliases or canonical_company_key(candidate.canonical_company_name) == key:
            return candidate
    return None
