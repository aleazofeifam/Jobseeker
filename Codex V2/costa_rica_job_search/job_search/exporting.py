from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import AppConfig
from .models import Eligibility, JobPosting, JobStatus, SourceType, WorkplaceType


def _frame(jobs: list[JobPosting]) -> pd.DataFrame:
    rows = [job.export_dict() for job in jobs]
    frame = pd.DataFrame(rows)
    if frame.empty:
        return frame
    preferred = list(JobPosting.model_fields.keys())
    preferred = [column for column in preferred if column != "raw" and column in frame.columns]
    extras = [column for column in frame.columns if column not in preferred]
    frame = frame[preferred + extras]
    return frame.fillna("no publicado")


def _write(frame: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, encoding="utf-8")


def export_jobs(jobs: list[JobPosting], config: AppConfig) -> dict[str, Path]:
    output = Path(config.paths.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    active = [job for job in jobs if job.status in {JobStatus.ACTIVE, JobStatus.REVIEW}]
    files: dict[str, tuple[Path, list[JobPosting]]] = {
        "all": (output / "jobs_all.csv", jobs),
        "high_priority": (
            output / "jobs_high_priority.csv",
            [job for job in active if job.match_score >= config.scoring.high_priority_threshold],
        ),
        "remote_cr_eligible": (
            output / "jobs_remote_cr_eligible.csv",
            [job for job in active if job.workplace_type == WorkplaceType.REMOTE and job.costa_rica_eligible == Eligibility.YES],
        ),
        "near_tres_rios": (
            output / "jobs_near_tres_rios.csv",
            [job for job in active if job.estimated_commute_category in {"Muy cerca", "Cerca"}],
        ),
        "recruiters": (
            output / "jobs_recruiters.csv",
            [job for job in active if job.source_type in {SourceType.RECRUITER, SourceType.TALENT_NETWORK}],
        ),
        "review_required": (
            output / "jobs_review_required.csv",
            [job for job in jobs if job.status == JobStatus.REVIEW or job.costa_rica_eligible == Eligibility.REVIEW],
        ),
    }
    result: dict[str, Path] = {}
    for name, (path, subset) in files.items():
        _write(_frame(subset), path)
        result[name] = path
    return result
