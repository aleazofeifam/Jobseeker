"""Scoring 0–100 con bonificaciones y penalizaciones según especificación."""
from __future__ import annotations

import re
from datetime import date
from typing import Any, Optional

from job_search.models import Eligibility, WorkplaceType
from job_search.normalize import is_entry_level, match_role, normalize_text

DEFAULT_WEIGHTS: dict[str, Any] = {
    "role_max": 30,
    "industry_max": 20,
    "seniority_max": 15,
    "location_max": 15,
    "transfer_max": 10,
    "freshness_max": 10,
    "bonus": {
        "azure": 8,
        "databricks_ecosystem": 8,   # databricks, lakehouse, spark, data platform
        "other_platforms": 6,        # snowflake, aws, gcp, salesforce, oracle, sap, servicenow
        "team_management": 5,
        "latam_scope": 5,
        "enterprise_accounts": 4,
        "retention_expansion": 3,
    },
    "penalty": {
        "entry_level": -25,
        "coding_heavy": -20,
        "manufacturing": -20,
        "location_incompatible": -30,
        "not_verifiable": -15,
        "stale_45d": -10,
    },
}

_TEAM = re.compile(r"\b(manage|lead|build) (a |your |the )?team\b|\bdirect reports\b|\bpeople manager\b"
                   r"|\bliderar (un )?equipo\b|\bequipo a cargo\b|\bteam of \d+", re.I)
_LATAM_SCOPE = re.compile(r"\blatam\b|\blatin america\b|\blatinoam[eé]rica\b|\bcentral america\b"
                          r"|\bcentroam[eé]rica\b|\bspanish latam\b", re.I)
_ENTERPRISE_ACC = re.compile(r"\benterprise accounts?\b|\bfortune 500\b|\bstrategic accounts?\b"
                             r"|\bnamed accounts?\b|\bcuentas estrat[eé]gicas\b", re.I)
_RETENTION = re.compile(r"\bretention\b|\bexpansion\b|\brenewals?\b|\badoption\b|\bnet revenue retention\b"
                        r"|\bnrr\b|\bchurn\b|\bupsell\b", re.I)
_CODING = re.compile(r"\b(python|java|c\+\+|golang|kubernetes|terraform)\b.{0,60}\b(required|proficien|expert"
                     r"|hands[- ]on coding|write code)\b|\bsoftware engineer\b|\bdeveloper\b(?! relations)", re.I)
_MANUFACTURING = re.compile(r"\b(manufactur|plant (engineer|manager)|production line|quality (engineer|assurance)"
                            r"\b(?!.{0,40}(software|saas|data))|shop floor|molding|assembly line|gmp\b)", re.I)
_OTHER_PLATFORMS = {"snowflake", "aws", "gcp", "salesforce", "oracle", "sap", "servicenow"}
_DBX_ECOSYSTEM = {"databricks", "lakehouse", "spark", "data platform", "data lakehouse"}
_TRANSFER = re.compile(r"\bmicrosoft\b|\bazure\b|\bdatabricks\b|\bspark\b|\blakehouse\b", re.I)
_ADJACENT_CLOUD = re.compile(r"\baws\b|\bgoogle cloud\b|\bsnowflake\b|\bhyperscaler\b|\bcloud provider\b", re.I)


def _w(weights: dict[str, Any] | None) -> dict[str, Any]:
    merged = {**DEFAULT_WEIGHTS, **(weights or {})}
    merged["bonus"] = {**DEFAULT_WEIGHTS["bonus"], **(weights or {}).get("bonus", {})}
    merged["penalty"] = {**DEFAULT_WEIGHTS["penalty"], **(weights or {}).get("penalty", {})}
    return merged


def role_score(title: str, description: str, weights: dict[str, Any] | None = None) -> int:
    w = _w(weights)["role_max"]
    _, tier = match_role(title, description)
    if tier == 1:
        return w
    if tier == 2:
        return int(w * 0.7)
    return 0


def industry_score(technologies: list[str], weights: dict[str, Any] | None = None) -> int:
    w = _w(weights)["industry_max"]
    core = {"cloud", "saas", "enterprise software", "data platform", "analytics",
            "artificial intelligence", "generative ai", "cybersecurity", "observability",
            "devops", "database", "data warehouse", "data lakehouse", "crm", "erp",
            "fintech", "digital transformation", "customer experience technology",
            "azure", "aws", "gcp", "snowflake", "databricks", "salesforce", "oracle",
            "sap", "servicenow", "spark", "lakehouse", "microsoft"}
    hits = len(core.intersection(technologies))
    if hits >= 2:
        return w
    if hits == 1:
        return int(w * 0.6)
    return 0


def seniority_score(seniority: Optional[str], weights: dict[str, Any] | None = None) -> int:
    w = _w(weights)["seniority_max"]
    if seniority in {"vp+", "director", "senior manager"}:
        return w
    if seniority == "manager":
        return int(w * 0.85)
    if seniority == "senior":
        return int(w * 0.6)
    return 0


def location_score(
    workplace: WorkplaceType,
    zone_priority: Optional[int],
    eligibility: Eligibility,
    remote_region: Optional[str],
    weights: dict[str, Any] | None = None,
) -> int:
    w = _w(weights)["location_max"]
    if eligibility == Eligibility.NO:
        return 0
    if workplace in (WorkplaceType.ONSITE, WorkplaceType.HYBRID):
        return {1: w, 2: int(w * 0.8), 3: int(w * 0.6)}.get(zone_priority or 0, int(w * 0.35))
    if workplace == WorkplaceType.REMOTE:
        if remote_region in ("Costa Rica", "Central America"):
            return int(w * 0.9)
        if remote_region in ("Worldwide", "GMT-6 overlap"):
            return int(w * 0.75)
        if remote_region in ("LATAM", "Americas"):
            return int(w * 0.65)
        return int(w * 0.5)
    return int(w * 0.35)  # modalidad desconocida


def transfer_score(text: str, weights: dict[str, Any] | None = None) -> int:
    w = _w(weights)["transfer_max"]
    if _TRANSFER.search(text):
        return w
    if _ADJACENT_CLOUD.search(text):
        return int(w * 0.6)
    return 0


def freshness_score(posted: Optional[date], today: Optional[date] = None,
                    weights: dict[str, Any] | None = None) -> int:
    w = _w(weights)["freshness_max"]
    if posted is None:
        return int(w * 0.4)
    days = ((today or date.today()) - posted).days
    if days <= 7:
        return w
    if days <= 21:
        return int(w * 0.8)
    if days <= 45:
        return int(w * 0.5)
    return int(w * 0.2)


def bonuses_and_penalties(
    title: str,
    description: str,
    technologies: list[str],
    eligibility: Eligibility,
    posted: Optional[date],
    verified_active: Optional[bool],
    today: Optional[date] = None,
    weights: dict[str, Any] | None = None,
) -> tuple[int, list[str]]:
    w = _w(weights)
    bonus, penalty = w["bonus"], w["penalty"]
    delta = 0
    notes: list[str] = []
    text = f"{title}\n{description}"

    if "azure" in technologies:
        delta += bonus["azure"]; notes.append(f"+{bonus['azure']} Azure")
    if _DBX_ECOSYSTEM.intersection(technologies):
        delta += bonus["databricks_ecosystem"]; notes.append(f"+{bonus['databricks_ecosystem']} Databricks/lakehouse/Spark")
    if _OTHER_PLATFORMS.intersection(technologies):
        delta += bonus["other_platforms"]; notes.append(f"+{bonus['other_platforms']} plataforma enterprise")
    if _TEAM.search(text):
        delta += bonus["team_management"]; notes.append(f"+{bonus['team_management']} gestión de equipo")
    if _LATAM_SCOPE.search(text):
        delta += bonus["latam_scope"]; notes.append(f"+{bonus['latam_scope']} alcance LATAM")
    if _ENTERPRISE_ACC.search(text):
        delta += bonus["enterprise_accounts"]; notes.append(f"+{bonus['enterprise_accounts']} cuentas enterprise")
    if _RETENTION.search(text):
        delta += bonus["retention_expansion"]; notes.append(f"+{bonus['retention_expansion']} retención/expansión")

    if is_entry_level(title, description):
        delta += penalty["entry_level"]; notes.append(f"{penalty['entry_level']} rol entry/SDR-BDR")
    if _CODING.search(text) and role_score(title, description, weights) == 0:
        delta += penalty["coding_heavy"]; notes.append(f"{penalty['coding_heavy']} perfil de programación")
    if _MANUFACTURING.search(normalize_text(text)):
        delta += penalty["manufacturing"]; notes.append(f"{penalty['manufacturing']} manufactura/planta")
    if eligibility == Eligibility.NO:
        delta += penalty["location_incompatible"]; notes.append(f"{penalty['location_incompatible']} ubicación incompatible")
    if verified_active is False:
        delta += penalty["not_verifiable"]; notes.append(f"{penalty['not_verifiable']} vigencia no comprobable")
    if posted is not None and ((today or date.today()) - posted).days > 45:
        delta += penalty["stale_45d"]; notes.append(f"{penalty['stale_45d']} más de 45 días sin actualización")

    return delta, notes


def total_score(
    *,
    role: int,
    industry: int,
    seniority: int,
    location: int,
    transfer: int,
    freshness: int,
    adjustments: int,
) -> int:
    raw = role + industry + seniority + location + transfer + freshness + adjustments
    return max(0, min(100, raw))
