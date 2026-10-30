from __future__ import annotations

import argparse
import asyncio
import json
import sys

from dotenv import load_dotenv

from .config import load_config
from .db import Database
from .exporting import export_jobs
from .linkedin import linkedin_queries, linkedin_search_urls
from .logging_setup import configure_logging
from .models import JobPosting
from .pipeline import run_pipeline, test_source
from .reporting import generate_report


def _common_parser(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--config", default="config.yaml", help="Ruta al archivo config.yaml")
    parser.add_argument("--log-level", default="INFO")
    parser.add_argument("--plain-logs", action="store_true", help="Usar logs legibles en lugar de JSON")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m job_search", description="Monitor de oportunidades laborales para Costa Rica")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run = subparsers.add_parser("run", help="Ejecutar extracción, scoring, persistencia y reportes")
    _common_parser(run)
    run.add_argument("--source", help="Ejecutar solamente una fuente por nombre o empresa")
    run.add_argument("--remote-only", action="store_true")
    run.add_argument("--near-tres-rios", action="store_true")
    run.add_argument("--dry-run", action="store_true")
    run.add_argument("--max-pages", type=int, default=3)

    export = subparsers.add_parser("export", help="Regenerar archivos CSV desde SQLite")
    _common_parser(export)

    report = subparsers.add_parser("report", help="Regenerar report.html desde SQLite")
    _common_parser(report)

    test = subparsers.add_parser("test-source", help="Probar una sola fuente sin persistir")
    _common_parser(test)
    test.add_argument("source")
    test.add_argument("--max-pages", type=int, default=1)
    test.add_argument("--limit", type=int, default=10)

    linkedin = subparsers.add_parser("linkedin", help="Generar búsquedas Boolean manuales para LinkedIn")
    _common_parser(linkedin)
    linkedin.add_argument("--urls", action="store_true", help="Mostrar URLs listas para abrir")

    return parser


def _print_jobs(jobs: list[JobPosting], limit: int = 20) -> None:
    for job in sorted(jobs, key=lambda item: item.match_score, reverse=True)[:limit]:
        print(f"{job.match_score:5.1f} | {job.status.value:8} | {job.title} | {job.employer_name or 'no publicado'}")
        print(f"        {job.location_text or 'no publicado'} | {job.costa_rica_eligible.value} | {job.application_url}")


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    args = build_parser().parse_args(argv)
    configure_logging(args.log_level, json_logs=not args.plain_logs)
    config = load_config(args.config)

    if args.command == "run":
        result = asyncio.run(
            run_pipeline(
                config,
                source_filter=args.source,
                remote_only=args.remote_only,
                near_tres_rios=args.near_tres_rios,
                dry_run=args.dry_run,
                max_pages=max(1, args.max_pages),
            )
        )
        print(json.dumps(result.summary.model_dump(mode="json"), indent=2, ensure_ascii=False))
        print("\nResultados principales:")
        _print_jobs(result.view_jobs)
        if result.output_files:
            print("\nArchivos generados:")
            for name, output_path in result.output_files.items():
                print(f"- {name}: {output_path}")
        return 0 if result.summary.sources_succeeded else 2

    if args.command == "export":
        database = Database(config.paths.database)
        files = export_jobs(database.load_jobs(include_expired=True), config)
        for name, export_path in files.items():
            print(f"{name}: {export_path}")
        return 0

    if args.command == "report":
        database = Database(config.paths.database)
        run_id = database.latest_run_id()
        report_path = generate_report(
            database.load_jobs(include_expired=True),
            config,
            new_jobs=database.new_jobs_in_run(run_id) if run_id else [],
            expired_jobs=database.expired_in_run(run_id) if run_id else [],
        )
        print(report_path)
        return 0

    if args.command == "test-source":
        try:
            jobs = asyncio.run(test_source(config, args.source, max_pages=max(1, args.max_pages)))
        except Exception as exc:
            print(f"La fuente no pudo probarse: {exc}", file=sys.stderr)
            return 2
        _print_jobs(jobs, limit=max(1, args.limit))
        print(f"Total: {len(jobs)}")
        return 0

    if args.command == "linkedin":
        data = linkedin_search_urls() if args.urls else linkedin_queries()
        for name, value in data.items():
            print(f"\n[{name}]\n{value}")
        return 0

    return 1
