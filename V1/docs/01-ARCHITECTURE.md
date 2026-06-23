# 01 — Arquitectura

## Diagrama de componentes

```mermaid
flowchart TB
  subgraph ui [Frontend Next.js :3000]
    Search["/"]
    Companies["/companies"]
    Pipeline["/pipeline"]
    Profile["/profile"]
    Compare["/compare"]
  end

  subgraph api [FastAPI :8000]
    Searches["/api/searches"]
    PipelineAPI["/api/pipeline"]
    Connectors["/api/target-companies"]
    CareerOps["/api/career-ops"]
    ProfileAPI["/api/profile"]
  end

  subgraph async [Celery Worker]
    SearchTask[execute_search_task]
    CrawlTask[crawl_ats_task / crawl_company_task]
    CareerTasks[evaluate / triage / tailor / research]
  end

  subgraph data [PostgreSQL + pgvector]
    Jobs[(jobs + embeddings)]
    CRM[(pipeline + events + company_memory)]
    CareerOpsDB[(user_profiles + evaluations + artifacts)]
    CompaniesDB[(target_companies)]
  end

  subgraph external [Fuentes externas]
    ATS[Greenhouse / Lever / Ashby]
    Live[Remotive / Arbeitnow]
    LLM[OpenRouter API]
  end

  ui --> api
  api --> async
  async --> data
  async --> external
  CareerOps --> LLM
  Connectors --> ATS
  SearchTask --> Live
```

## Capas del backend

```
backend/app/
├── main.py                 # FastAPI app, CORS, router registration
├── config.py               # Settings (pydantic-settings, .env)
├── api/routes/             # HTTP endpoints (thin controllers)
├── pipeline/               # Lógica de negocio principal
│   ├── orchestrator.py     # execute_search — corazón de búsqueda
│   ├── normalizer.py       # RawJob → NormalizedJobData
│   ├── dedupe/             # Deduplicación multi-fuente
│   ├── scoring/            # final_score, rank_jobs
│   ├── personalization/    # Ajustes por company memory
│   ├── ingestion/          # ATS crawler, upsert_job
│   ├── crm/                  # Pipeline, eventos, company identity
│   └── companies/            # ATS discovery, validation
├── career_ops/             # Módulo IA (skills + runner + prompts)
├── llm/                    # Cliente OpenRouter
├── connectors/             # Adaptadores por fuente de jobs
├── embeddings/             # BGE-M3 encode
├── db/models/              # SQLAlchemy ORM
└── workers/                # Celery task definitions
```

## Pipeline de búsqueda (`execute_search`)

Archivo: `backend/app/pipeline/orchestrator.py`

```
1. search_index(db, query, filters)
   └── Hasta 150 jobs del índice local filtrados por keywords

2. Conectores live (Remotive, Arbeitnow)
   └── Hasta 50 jobs cada uno, normalizados

3. dedupe_jobs(normalized_jobs)
   └── Agrupa por canonical_fingerprint / duplicate_group_id

4. Cap MAX_EMBED=75 antes de embedding (evita OOM en Docker CPU)

5. embed_texts(query) + embed_texts(job titles) — batches de 16
   └── Similitud coseno → semantic_scores

6. rank_jobs(deduped, filters, semantic_scores)
   └── final_score compuesto (semantic + freshness + filter + quality + source)

7. apply_personalization(ranked, pipeline_items, company_memories)
   └── personalized_score + adjustments[] (boost/penalize por memoria)

8. Persist top 75 → upsert_job + SearchResult rows
   └── search.status = complete
```

**Importante:** La búsqueda es **async vía Celery**. El frontend hace polling a `GET /api/searches/{id}` cada ~1.5s.

## Pipeline de ingestion ATS

Archivo: `backend/app/pipeline/ingestion/ats_crawler.py`

```
crawl_ats_boards(db)           # Todas las empresas verified+active
crawl_company_board(db, id)    # Una empresa

Por cada job del conector ATS:
  normalize_raw_job(raw)
  upsert_job(db, normalized)   # Dedupe por fingerprint, embed si falta
  (try/except por job — un job malo no aborta el crawl)
```

**Triggers:**
- Celery beat cada `CELERY_BEAT_ATS_HOURS` (default 12h)
- `POST /api/ingestion/trigger`
- `POST /api/target-companies/{id}/crawl`
- Career Ops scan → `crawl_company_task.delay()` (async)

## CRM — Event sourcing ligero

Archivos: `backend/app/pipeline/crm/`

```
ApplicationPipelineItem
  ├── frozen_snapshot (JSONB) — copia del job al guardar
  ├── kanban_stage_id — proyectado desde eventos
  └── application_events[] — append-only

append_event(item, event_type, ...)
  └── STAGE_EVENT_MAP proyecta etapa Kanban
  └── applied_at, follow_up_date, user_notes actualizados
```

**Principio:** Los eventos son la fuente de verdad; el stage del item es una proyección.

## Career Ops — capas

```
API route (career_ops.py)
    → runner.py (DB + persistencia)
        → skills/*.py (prompts + LLM)
            → llm/openrouter_client.py
            → career_ops/prompts/*.md (referencias MIT)
```

Patrón sync vs async:
- Sync: respuesta inmediata (scan validate, track/stats, apply-assist corto)
- Async (`async_mode: true`): Celery task → persist → poll GET endpoint

## Frontend

- **App Router** Next.js 15, client components (`"use client"`) en páginas interactivas.
- **api-client.ts** — único punto de llamadas HTTP; tipos TypeScript para respuestas.
- **Componentes:** `components/career-ops/`, `components/jobs/`, `components/search/`.
- **Build:** Imagen Docker hace `npm run build`; cambios en frontend requieren `docker compose build frontend`.

## Decisiones arquitectónicas documentadas

Ver carpeta `adr/`:
- ADR-001 Local-first persistence
- ADR-002 pgvector semantic search
- ADR-003 Canonical fingerprint CRM
- ADR-004 Event-sourced pipeline projection
- ADR-005 Career Ops via OpenRouter
- ADR-006 create_all vs Alembic
- ADR-007 Celery async boundaries
- ADR-008 Scan crawl async + ingestion resilience

## Puntos de extensión naturales

| Quiero añadir… | Empezar en… |
|----------------|-------------|
| Nuevo conector de jobs | `backend/app/connectors/{name}/`, registrar en `registry.py` |
| Nuevo filtro de búsqueda | `orchestrator.py` search_index + frontend Filters |
| Nueva skill Career Ops | `career_ops/skills/`, `runner.py`, `career_ops.py` route |
| Nueva etapa Kanban | `scripts/seed.py` kanban_stages + frontend STAGE_SLUGS |
| Nueva tabla DB | `db/models/__init__.py` + `make init-db` |
