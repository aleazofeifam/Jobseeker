FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN useradd --create-home --uid 10001 appuser
COPY pyproject.toml README.md config.yaml /app/
COPY job_search /app/job_search
RUN pip install --upgrade pip && pip install .

RUN mkdir -p /app/output /app/data && chown -R appuser:appuser /app
USER appuser

ENTRYPOINT ["python", "-m", "job_search"]
CMD ["run", "--max-pages", "2"]
