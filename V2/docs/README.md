# Jobseeker V2 - AI-Powered Job Aggregator & CRM

## Context for LLMs
This documentation is optimized for AI Assistants and LLMs to quickly grasp the architecture, business logic, and tech stack of the Jobseeker V2 project. If you are an AI reading this, treat `docs/` as the single source of truth for the project's state.

## Project Purpose
Jobseeker V2 is a personalized, self-hosted, "local-first" job aggregator. It bypasses LinkedIn and traditional job boards by directly scraping the official career pages (and ATS like Greenhouse, Lever, Ashby) of a curated list of companies. It uses AI to infer visa sponsorship eligibility, geographic remote scope, and generates semantic embeddings for natural language search. It includes a Kanban CRM to track applications.

## Tech Stack
### Backend (`/backend`)
- **Framework**: FastAPI (Python 3.12)
- **Database**: PostgreSQL 16 + `pgvector` (for semantic search)
- **ORM**: SQLAlchemy (Async) + Alembic for migrations
- **Background Tasks**: Celery + Redis (Beat for cron jobs, Worker for execution)
- **Scraping**: `Crawl4AI` & `Scrapling` (Playwright-based bypass for Cloudflare), custom ATS API endpoints (Greenhouse, Lever, Ashby)
- **AI/ML Local**: HuggingFace `sentence-transformers` (`intfloat/multilingual-e5-small`) for local semantic embeddings and NLP inferences.
- **LLM Agent**: OpenRouter (default: Kimi/Moonshot AI) using OpenAI Python SDK for Natural Language querying via Function Calling.

### Frontend (`/frontend`)
- **Framework**: Next.js 14 (App Router, React 18, TypeScript)
- **Styling**: Tailwind CSS + Shadcn UI
- **Icons**: Lucide React
- **Markdown**: `react-markdown` for the AI Chatbot

### Infrastructure
- **Containerization**: Docker & Docker Compose (`docker-compose.yml`)
- **Data Persistence**: Postgres uses local bind mounts (`./data/postgres`) ensuring zero data loss across container rebuilds.

## Core Workflows
1. **Target Companies (`TargetCompany`)**: User adds a company and its ATS URL or Official Careers Page.
2. **Ingestion (`Celery Beat`)**: Every 6 hours, workers scrape jobs. For standard ATS, JSON APIs are used. For official pages, headless browsers extract Markdown.
3. **Inference pipeline**: The backend automatically determines:
   - `remote_scope`: (worldwide, region_eu, us_only, etc.)
   - `eligibility_flag`: (accessible, us_citizen_clearance_required, sponsorship_unlikely)
4. **Vectorization**: Job titles/descriptions are converted to 384-dimensional vectors via `pgvector`.
5. **Search**: Users can search using keywords, strict filters, OR natural language via the AI Chatbot.
6. **Garbage Collection**: Jobs older than 15 days are physically deleted to maintain database hygiene.
