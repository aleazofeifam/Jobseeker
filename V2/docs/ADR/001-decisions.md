# Architecture Decision Records (ADRs)

## 001 - PostgreSQL Bind Mount over Ephemeral Volumes
**Context**: Docker containers by default destroy data upon recreation. Initially, Postgres data lived inside an ephemeral volume, making it prone to data loss on `docker compose down`.
**Decision**: Migrate data to a physical Bind Mount (`./data/postgres`).
**Consequences**: Data is fully preserved across OS reboots and container upgrades. This data directory is tracked in git via `V2/data/postgres`.

## 002 - Advanced Scraper Tooling (Playwright + Crawl4AI)
**Context**: Not all companies use simple ATS (Applicant Tracking Systems) like Greenhouse or Ashby. Companies like ElevenLabs use custom pages or Workday, which require JS rendering and bypass Cloudflare.
**Decision**: Installed `crawl4ai` and `scrapling` inside the backend Docker container (via Playwright). 
**Consequences**: The ingestion worker is significantly heavier (requires headless chromium), but we can extract pure Markdown from almost any careers page.

## 003 - OpenRouter Function Calling for AI Chat
**Context**: The user wanted to execute natural language queries like "Show me sales roles".
**Decision**: Avoid direct Text-to-SQL logic. Instead, implemented **Agentic Function Calling**. The LLM calls a local tool `search_jobs(query, filters)`, allowing PostgreSQL `pgvector` and standard SQL `where` clauses to do the hard matching securely.
**Consequences**: No SQL injection risks. Higher accuracy. Required setting up an OpenRouter account with a compatible model (`moonshotai/kimi-k2.5`).

## 004 - 15-Day Garbage Collection
**Context**: Celery workers ingest hundreds of jobs. Keeping stale jobs pollutes the vector search space and wastes disk.
**Decision**: Created `cleanup_old_jobs` Celery Beat task.
**Consequences**: Runs every 24 hours and aggressively deletes jobs older than 15 days via SQLAlchemy `delete(Job).where(Job.posted_at < cutoff)`.
