from __future__ import annotations

from datetime import date

from job_search.db import Database
from job_search.exporting import export_jobs
from job_search.models import Eligibility, JobPosting, JobStatus, SourceType, WorkplaceType
from job_search.reporting import generate_report


def sample_job() -> JobPosting:
    return JobPosting(
        source="example",
        source_type=SourceType.EMPLOYER,
        employer_name="Example Data Cloud",
        title="Enterprise Account Executive",
        normalized_title="enterprise account executive",
        workplace_type=WorkplaceType.REMOTE,
        location_text="Remote Costa Rica",
        costa_rica_eligible=Eligibility.YES,
        eligibility_reason="Test fixture",
        status=JobStatus.ACTIVE,
        match_score=88,
        posted_date=date.today(),
        application_url="https://example.com/jobs/1",
        canonical_url="https://example.com/jobs/1",
        source_job_id="1",
    )


def test_missing_job_expires_after_two_successful_runs(tmp_path) -> None:
    database = Database(str(tmp_path / "jobs.sqlite"))
    first = database.start_run()
    database.upsert_jobs(first.run_id, [sample_job()])
    database.finish_run(first)

    second = database.start_run()
    assert database.mark_missing(second.run_id, ["example"], threshold=2) == []
    database.finish_run(second)

    third = database.start_run()
    expired = database.mark_missing(third.run_id, ["example"], threshold=2)
    database.finish_run(third)

    assert len(expired) == 1
    assert database.load_jobs()[0].status == JobStatus.EXPIRED


def test_exports_and_report_are_created(config, tmp_path) -> None:
    test_config = config.model_copy(
        update={
            "paths": config.paths.model_copy(
                update={
                    "database": str(tmp_path / "jobs.sqlite"),
                    "output_dir": str(tmp_path / "output"),
                    "report_file": str(tmp_path / "output" / "report.html"),
                }
            )
        }
    )
    jobs = [sample_job()]
    files = export_jobs(jobs, test_config)
    report = generate_report(jobs, test_config, new_jobs=jobs)

    assert len(files) == 6
    assert all(path.exists() for path in files.values())
    assert report.exists()
    assert "Enterprise Account Executive" in report.read_text(encoding="utf-8")
