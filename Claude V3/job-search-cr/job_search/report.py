"""Reporte HTML con resumen ejecutivo, top 20, tablas y novedades."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd
from jinja2 import Environment, FileSystemLoader, select_autoescape

from job_search.linkedin import build_linkedin_searches
from job_search.models import JobPosting
from job_search.settings import Settings

_TEMPLATES = Path(__file__).parent / "templates"


def _records(df: pd.DataFrame, limit: int | None = None) -> list[dict]:
    if limit:
        df = df.head(limit)
    return df.to_dict(orient="records")


def render_report(settings: Settings, df: pd.DataFrame, path: Path, *,
                  run_started: datetime, new_jobs: list[JobPosting],
                  expired_count: int) -> None:
    env = Environment(loader=FileSystemLoader(_TEMPLATES),
                      autoescape=select_autoescape(["html"]))
    tpl = env.get_template("report.html.j2")

    active = df[df["status"] == "active"]
    review = df[df["status"] == "review"]
    expired = df[df["status"] == "expired"]

    summary = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "run_started": run_started.strftime("%Y-%m-%d %H:%M UTC"),
        "total": len(df),
        "active": len(active),
        "review": len(review),
        "expired": len(expired),
        "high_priority": int((active["match_score"] >= 75).sum()) if len(active) else 0,
        "remote_cr": int(((active["workplace_type"] == "remote")
                          & (active["costa_rica_eligible"] == "yes")).sum()) if len(active) else 0,
        "near": int(active["estimated_commute_category"].isin(["muy cerca", "cerca"]).sum())
                if len(active) else 0,
        "new_count": len(new_jobs),
        "expired_this_run": expired_count,
    }

    top20 = _records(active.sort_values("match_score", ascending=False), 20)
    by_location = (
        active.groupby(["estimated_commute_category"], dropna=False)
        .agg(vacantes=("id", "count"), score_promedio=("match_score", "mean"))
        .reset_index().sort_values("vacantes", ascending=False)
    ) if len(active) else pd.DataFrame(columns=["estimated_commute_category", "vacantes", "score_promedio"])
    remote_companies = (
        active[active["workplace_type"] == "remote"]
        .groupby("employer_name").agg(vacantes=("id", "count"),
                                      mejor_score=("match_score", "max"))
        .reset_index().sort_values("mejor_score", ascending=False).head(30)
    ) if len(active) else pd.DataFrame(columns=["employer_name", "vacantes", "mejor_score"])
    recruiters = _records(
        df[df["source_type"].isin(["recruiter", "talent_network"])
           & df["status"].isin(["active", "review"])]
        .sort_values("match_score", ascending=False), 40)
    removed = _records(expired.sort_values("last_seen", ascending=False), 25)
    new_rows = [j.display_row() for j in
                sorted(new_jobs, key=lambda x: x.match_score, reverse=True)][:40]

    html = tpl.render(
        summary=summary, top20=top20,
        by_location=_records(by_location.round(1)),
        remote_companies=_records(remote_companies),
        recruiters=recruiters, new_rows=new_rows, removed=removed,
        linkedin=build_linkedin_searches(),
        base_name=settings.geo.base_name,
    )
    path.write_text(html, encoding="utf-8")
