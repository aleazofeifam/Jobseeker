from __future__ import annotations

from pathlib import Path

import pytest

from job_search.config import AppConfig, load_config


@pytest.fixture(scope="session")
def config() -> AppConfig:
    return load_config(Path(__file__).resolve().parents[1] / "config.yaml")
