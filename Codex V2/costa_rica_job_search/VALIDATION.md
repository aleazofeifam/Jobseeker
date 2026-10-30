# Validation report

The project was validated with the following checks:

```text
pytest -q
22 passed

ruff check .
All checks passed

mypy job_search
Success: no issues found in 33 source files

python -m pip wheel . --no-deps
Built costa_rica_job_search-1.0.0-py3-none-any.whl
```

A deterministic runtime smoke test also created and read:

- SQLite persistence.
- Six CSV exports.
- An HTML report containing a synthetic job.

## Environment note

The available validation runtime used Python 3.13.5. Python 3.12 was not installed in the execution environment. The project explicitly declares `>=3.12,<3.14`, uses no Python 3.13-only language features, and the supplied Dockerfile is based on `python:3.12-slim`.

## Network note

A live Remote OK diagnostic was attempted, but this sandbox could not resolve public DNS. The CLI returned a controlled source error instead of crashing the full pipeline. Live source behavior must be verified from a normal network using `python -m job_search test-source <source>` because career portals and ATS configurations change independently of the application.
