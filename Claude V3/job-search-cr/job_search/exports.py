"""Exportaciones: CSVs UTF-8 con URLs completas + reporte HTML."""
from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

import pandas as pd

from job_search.db import Database
from job_search.models import JobPosting
from job_search.report import render_report
from job_search.settings import Settings

log = logging.getLogger(__name__)

COLUMN_ORDER = [
    "id", "source", "source_type", "employer_name", "legal_employer_or_eor", "title",
    "normalized_title", "department", "seniority", "employment_type", "workplace_type",
    "country", "city", "location_text", "latitude", "longitude",
    "distance_from_tres_rios_km", "estimated_commute_category", "remote_region",
    "costa_rica_eligible", "eligibility_reason", "contractor_or_employee",
    "salary_min", "salary_max", "salary_currency", "compensation_period",
    "commission_or_ote", "technologies", "language_requirements", "posted_date",
    "closing_date", "first_seen", "last_seen", "application_url", "canonical_url",
    "source_job_id", "recruiter_name", "recruiter_company", "match_score",
    "location_score", "role_score", "industry_score", "seniority_score",
    "remote_eligibility_score", "freshness_score", "rejection_reason", "status",
    "description", "requirements",
]


def _frame(db: Database) -> pd.DataFrame:
    df = pd.read_sql("SELECT * FROM job_postings", db.engine)
    if df.empty:
        return pd.DataFrame(columns=COLUMN_ORDER)
    df = df.drop(columns=[c for c in df.columns if c not in COLUMN_ORDER], errors="ignore")
    for col in COLUMN_ORDER:
        if col not in df.columns:
            df[col] = None
    for col in ("salary_min", "salary_max", "salary_currency", "compensation_period",
                "commission_or_ote", "closing_date"):
        df[col] = df[col].where(df[col].notna(), "no publicado")
    return df[COLUMN_ORDER].sort_values("match_score", ascending=False)


def _save(df: pd.DataFrame, path: Path) -> None:
    df.to_csv(path, index=False, encoding="utf-8-sig")
    log.info("Exportado %s (%d filas)", path.name, len(df))


def export_all(settings: Settings, db: Database, *, near_focus: bool = False,
               remote_focus: bool = False) -> dict[str, Path]:
    out = settings.data_dir
    out.mkdir(parents=True, exist_ok=True)
    df = _frame(db)
    active = df[df["status"] == "active"]

    paths: dict[str, Path] = {}
    paths["all"] = out / "jobs_all.csv"
    _save(df, paths["all"])

    paths["high"] = out / "jobs_high_priority.csv"
    _save(active[active["match_score"] >= 75], paths["high"])

    paths["remote"] = out / "jobs_remote_cr_eligible.csv"
    _save(active[(active["workplace_type"] == "remote")
                 & (active["costa_rica_eligible"] == "yes")], paths["remote"])

    paths["near"] = out / "jobs_near_tres_rios.csv"
    near = active[active["estimated_commute_category"].isin(["muy cerca", "cerca"])]
    _save(near.sort_values(["distance_from_tres_rios_km", "match_score"],
                           ascending=[True, False]), paths["near"])

    paths["recruiters"] = out / "jobs_recruiters.csv"
    rec = df[df["source_type"].isin(["recruiter", "talent_network"])
             & df["status"].isin(["active", "review"])]
    _save(rec, paths["recruiters"])

    paths["review"] = out / "jobs_review_required.csv"
    rev = df[(df["status"] == "review") | (df["costa_rica_eligible"] == "review")]
    _save(rev[rev["status"] != "rejected"], paths["review"])

    if near_focus:
        log.info("Foco --near-tres-rios: revisar %s", paths["near"])
    if remote_focus:
        log.info("Foco --remote-only: revisar %s", paths["remote"])
    return paths


def write_report(settings: Settings, db: Database, *, run_started: datetime,
                 new_jobs: Optional[list[JobPosting]] = None,
                 expired_count: int = 0) -> Path:
    df = _frame(db)
    path = settings.data_dir / "report.html"
    render_report(settings, df, path, run_started=run_started,
                  new_jobs=new_jobs or [], expired_count=expired_count)
    log.info("Reporte generado en %s", path)
    return path
