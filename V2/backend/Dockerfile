FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install python dependencies
COPY pyproject.toml .
# We just need the requirements from pyproject.toml, so we can install . directly
COPY . .
RUN pip install -e .

# Install playwright browsers (for crawl4ai and scrapling)
RUN playwright install chromium
RUN playwright install-deps chromium

EXPOSE 8000

# Run uvicorn by default
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
