"""Prueba de extremo a extremo sin red: enriquecer → persistir → exportar → reporte."""
from datetime import date, datetime, timedelta

import pandas as pd

from job_search.db import Database, JobRow, RunRow
from job_search.dedupe import mark_duplicates
from job_search.exports import export_all, write_report
from job_search.geo import Geocoder
from job_search.models import RawJob
from job_search.pipeline import enrich, row_to_job, should_skip
from job_search.settings import Settings, SourceConfig


def _settings(tmp_path) -> Settings:
    return Settings(data_dir=tmp_path, keywords={"titles": ["Account Executive"]})


def _geocoder(settings: Settings) -> Geocoder:
    return Geocoder(settings.geo)  # solo diccionario offline


def _raws() -> list[tuple[RawJob, SourceConfig]]:
    employer = SourceConfig(name="databricks", connector="greenhouse",
                            source_type="employer", employer="Databricks",
                            remote_source=True, params={"board": "databricks"})
    board = SourceConfig(name="remoteok", connector="remoteok",
                         source_type="job_board", remote_source=True)
    onsite_src = SourceConfig(name="microsoft", connector="microsoft",
                              source_type="employer", employer="Microsoft")
    good = RawJob(
        title="Enterprise Account Executive - LATAM",
        application_url="https://boards.greenhouse.io/databricks/jobs/1001?gh_src=abc",
        source_job_id="1001",
        location_text="Remote - Costa Rica",
        description=("Sell the Databricks lakehouse platform on Azure and Spark to "
                     "enterprise accounts across Latin America. Drive renewals and "
                     "expansion with strategic accounts."),
        posted_date=date.today() - timedelta(days=2),
        workplace_hint="remote",
    )
    dup = RawJob(
        title="Enterprise Account Executive - LATAM",
        application_url="https://remoteok.com/remote-jobs/999",
        employer_name="Databricks",
        location_text="Remote - LATAM",
        description=good.description,
        posted_date=date.today() - timedelta(days=2),
        workplace_hint="remote",
    )
    onsite = RawJob(
        title="Account Executive",
        application_url="https://jobs.careers.microsoft.com/global/en/job/171",
        source_job_id="171",
        location_text="San José, Costa Rica",
        description="Azure sales role covering enterprise accounts in Central America.",
        posted_date=date.today() - timedelta(days=5),
        workplace_hint="hybrid",
    )
    us_only = RawJob(
        title="Sales Director",
        application_url="https://example.com/jobs/55",
        location_text="Remote - United States",
        description="This role is US only and requires US work authorization.",
        posted_date=date.today() - timedelta(days=1),
    )
    irrelevant = RawJob(
        title="Warehouse Operator",
        application_url="https://example.com/jobs/77",
        location_text="Cartago, Costa Rica",
        description="Forklift operation on the assembly line.",
    )
    return [(good, employer), (dup, board), (onsite, onsite_src),
            (us_only, employer), (irrelevant, employer)]


def test_pipeline_offline_end_to_end(tmp_path):
    settings = _settings(tmp_path)
    geocoder = _geocoder(settings)
    now = datetime(2026, 7, 18, 12, 0)

    jobs = []
    skipped = 0
    for raw, src in _raws():
        if should_skip(raw, settings):
            skipped += 1
            continue
        jobs.append(enrich(raw, src, settings, geocoder))
    assert skipped == 1, "El operador de bodega debe filtrarse por irrelevancia"

    good = next(j for j in jobs if j.source == "databricks" and "1001" in (j.source_job_id or ""))
    assert good.match_score >= 75
    assert str(good.costa_rica_eligible) == "yes"
    assert "gh_src" not in good.canonical_url
    us = next(j for j in jobs if "example.com/jobs/55" in j.application_url)
    assert str(us.status) == "rejected" and str(us.costa_rica_eligible) == "no"
    onsite = next(j for j in jobs if j.source == "microsoft")
    assert onsite.estimated_commute_category in ("cerca", "muy cerca")
    assert onsite.distance_from_tres_rios_km is not None

    db = Database(settings.db_path)
    with db.session() as s:
        s.add(RunRow(started_at=now, sources="test"))
        new_flags = [db.upsert_job(s, j, now) for j in jobs]
        assert all(new_flags)
        s.commit()
        rows = s.query(JobRow).filter(JobRow.status.in_(["active", "review"])).all()
        models = [row_to_job(r) for r in rows]
        mark_duplicates(models)
        by_id = {m.id: m for m in models}
        for r in rows:
            r.status = str(by_id[r.id].status)
            r.rejection_reason = by_id[r.id].rejection_reason
        s.commit()

    with db.session() as s:
        dup_row = s.query(JobRow).filter(JobRow.source == "remoteok").one()
        assert dup_row.status == "rejected"
        assert "databricks" in (dup_row.rejection_reason or "").lower() \
            or "greenhouse.io" in (dup_row.rejection_reason or "")

    paths = export_all(settings, db)
    for p in paths.values():
        assert p.exists(), f"Falta {p}"
    high = pd.read_csv(paths["high"])
    assert (high["source"] == "databricks").any()
    assert not (high["application_url"].astype(str) == "").any()
    near = pd.read_csv(paths["near"])
    assert (near["source"] == "microsoft").any()

    report = write_report(settings, db, run_started=now, new_jobs=jobs, expired_count=0)
    html = report.read_text(encoding="utf-8")
    assert "Resumen ejecutivo" in html and "LinkedIn" in html
    assert "Enterprise Account Executive" in html


def test_reappearing_job_resets_and_missing_expires(tmp_path):
    settings = _settings(tmp_path)
    geocoder = _geocoder(settings)
    raw, src = _raws()[0]
    job = enrich(raw, src, settings, geocoder)
    db = Database(settings.db_path)
    t0 = datetime(2026, 7, 16, 12, 0)

    with db.session() as s:
        assert db.upsert_job(s, job, t0) is True
        s.commit()
    # dos ejecuciones sin verla → expira
    for i, t in enumerate([t0 + timedelta(days=1), t0 + timedelta(days=2)], start=1):
        with db.session() as s:
            expired = db.mark_missing(s, ["databricks"], set(), t)
            s.commit()
            assert expired == (1 if i == 2 else 0)
    with db.session() as s:
        row = s.query(JobRow).one()
        assert row.status == "expired"
    # reaparece → vuelve a activa
    with db.session() as s:
        assert db.upsert_job(s, job, t0 + timedelta(days=3)) is False
        s.commit()
        assert s.query(JobRow).one().status == "active"
