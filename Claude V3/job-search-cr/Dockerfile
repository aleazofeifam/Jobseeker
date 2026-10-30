FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY job_search ./job_search
RUN pip install --no-cache-dir .
COPY config.yaml ./config.yaml
# Los datos (SQLite, CSVs, report.html) se escriben en /app/data → montar volumen
VOLUME ["/app/data"]
CMD ["python", "-m", "job_search", "run"]
