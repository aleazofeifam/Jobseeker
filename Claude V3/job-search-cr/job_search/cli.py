"""CLI: python -m job_search {run|export|report|test-source|linkedin}."""
from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime, timezone

from job_search import __version__
from job_search.settings import load_settings


def _setup_logging(verbose: bool) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s :: %(message)s",
        datefmt="%H:%M:%S",
    )
    logging.getLogger("httpx").setLevel(logging.WARNING)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="job_search",
                                description="Buscador y monitor de oportunidades laborales (Costa Rica)")
    p.add_argument("--config", default="config.yaml", help="Ruta a config.yaml")
    p.add_argument("-v", "--verbose", action="store_true")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="Ejecuta la búsqueda completa")
    run.add_argument("--source", action="append", default=None,
                     help="Limitar a una fuente (repetible), p. ej. --source databricks")
    run.add_argument("--remote-only", action="store_true",
                     help="Solo fuentes de empleo remoto")
    run.add_argument("--near-tres-rios", action="store_true",
                     help="Enfatiza resultados cercanos a Tres Ríos")
    run.add_argument("--dry-run", action="store_true",
                     help="No escribe base de datos, exportaciones ni alertas")
    run.add_argument("--max-pages", type=int, default=5,
                     help="Máximo de páginas por fuente (defecto 5)")
    run.add_argument("--no-verify", action="store_true",
                     help="Omite la verificación de vigencia de URLs")

    sub.add_parser("export", help="Regenera los CSVs desde la base de datos")
    sub.add_parser("report", help="Regenera el reporte HTML")

    test = sub.add_parser("test-source", help="Prueba una fuente y muestra ejemplos")
    test.add_argument("name", help="Nombre de la fuente en config.yaml")
    test.add_argument("--max-pages", type=int, default=1)

    sub.add_parser("linkedin", help="Genera las búsquedas Boolean de LinkedIn")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    _setup_logging(args.verbose)
    log = logging.getLogger("job_search")
    settings = load_settings(args.config)

    if args.command == "run":
        from job_search.pipeline import run_pipeline

        result = run_pipeline(
            settings,
            source_filter=args.source,
            remote_only=args.remote_only,
            near_tres_rios=args.near_tres_rios,
            dry_run=args.dry_run,
            max_pages=args.max_pages,
            do_verify=False if args.no_verify else None,
        )
        for name, err in result.errors.items():
            log.warning("Fuente con error: %s → %s", name, err)
        if result.dry_run:
            print(f"\n[DRY-RUN] {sum(result.fetched.values())} vacantes relevantes "
                  f"({result.skipped_irrelevant} descartadas). Top 15:")
            for j in result.jobs_preview[:15]:
                print(f"  [{j.match_score:>3}] {j.title} — {j.employer_name} "
                      f"({j.location_text or 'sin ubicación'}) [{j.status}]")
            return 0
        print(f"\nFuentes OK: {len(result.fetched)} · con error: {len(result.errors)}")
        print(f"Nuevas: {len(result.new_jobs)} · Activas totales: {result.total_active} "
              f"· Expiradas esta ejecución: {result.expired}")
        print(f"Resultados en {settings.data_dir}/ (jobs_*.csv, report.html, jobs.sqlite)")
        return 0

    if args.command == "export":
        from job_search.db import Database
        from job_search.exports import export_all

        paths = export_all(settings, Database(settings.db_path))
        for p in paths.values():
            print(p)
        return 0

    if args.command == "report":
        from job_search.db import Database
        from job_search.exports import write_report

        path = write_report(settings, Database(settings.db_path),
                            run_started=datetime.now(timezone.utc).replace(tzinfo=None))
        print(path)
        return 0

    if args.command == "test-source":
        from job_search.db import Database
        from job_search.http import HttpClient
        from job_search.sources import build_source

        src = settings.source_by_name(args.name)
        if src is None:
            log.error("La fuente '%s' no existe en config.yaml", args.name)
            return 2
        db = Database(settings.db_path)
        http = HttpClient(settings.http)
        try:
            connector = build_source(src, http, db.ats_get, db.ats_set)
            jobs = connector.fetch(max_pages=args.max_pages)
        except Exception as exc:
            log.error("La fuente '%s' falló: %s", args.name, exc)
            return 1
        finally:
            http.close()
        print(f"{args.name}: {len(jobs)} vacantes. Primeras 10:")
        for j in jobs[:10]:
            print(f"  - {j.title} | {j.location_text or 'sin ubicación'} | {j.application_url}")
        return 0

    if args.command == "linkedin":
        from job_search.linkedin import render_markdown

        md = render_markdown()
        out = settings.data_dir / "linkedin_searches.md"
        out.write_text(md, encoding="utf-8")
        print(md)
        print(f"\nGuardado en {out}")
        return 0

    return 2


if __name__ == "__main__":
    sys.exit(main())
