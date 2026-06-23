# 07 — Mapa del codebase

> Raíz activa: `V1/`. Repo padre también contiene `V2/` (experimental, no documentado aquí).

## Estructura de alto nivel

```
V1/
├── docs/                    ← Documentación para humanos y LLMs
├── backend/                 ← FastAPI + Celery + pipeline
├── frontend/                ← Next.js UI
├── docker/                  ← Dockerfiles
├── data/                    ← Persistencia local (gitignored)
├── backups/                 ← SQL dumps (gitignored)
├── docker-compose.yml
├── Makefile
├── README.md
├── GAP_MASTER.md            ← Puntero a docs/GAP-MASTER.md
├── ATTRIBUTION.md
├── .env.example
├── target_companies*.yaml   ← Copias YAML (también en backend/data/)
└── GAP_MASTER.md
```

## Backend — `backend/`

```
backend/
├── app/
│   ├── main.py                      # FastAPI app, routers
│   ├── config.py                    # Settings pydantic-settings
│   │
│   ├── api/
│   │   ├── routes/
│   │   │   ├── searches.py          # POST/GET búsquedas + export CSV
│   │   │   ├── jobs.py              # GET job detail
│   │   │   ├── pipeline.py          # CRM Kanban
│   │   │   ├── connectors.py        # target-companies + ingestion
│   │   │   ├── company_memory.py    # /api/companies/memory
│   │   │   ├── profile.py           # /api/profile
│   │   │   └── career_ops.py        # /api/career-ops/*
│   │   └── schemas/__init__.py      # Pydantic request/response models
│   │
│   ├── db/
│   │   ├── base.py                  # DeclarativeBase
│   │   ├── session.py               # SessionLocal, get_db
│   │   └── models/__init__.py       # TODOS los modelos ORM (22 tablas)
│   │
│   ├── pipeline/
│   │   ├── orchestrator.py          # execute_search — corazón búsqueda
│   │   ├── normalizer.py            # RawJob → NormalizedJobData
│   │   ├── query_expansion.py       # Expansión keywords
│   │   ├── dedupe/pipeline.py       # Dedupe multi-fuente
│   │   ├── scoring/final_score.py   # Ranking compuesto
│   │   ├── personalization/rank_adjustments.py
│   │   ├── inference/eligibility.py # Flags elegibilidad geo
│   │   ├── ingestion/ats_crawler.py # Crawl + upsert jobs
│   │   ├── companies/
│   │   │   ├── ats_discovery.py     # Detect ATS from URL
│   │   │   └── validation.py        # Validate slug vs API
│   │   └── crm/
│   │       ├── pipeline_service.py  # save_job, mark_applied
│   │       ├── events.py            # append_event, STAGE_EVENT_MAP
│   │       ├── company_identity.py  # resolve_company_memory
│   │       ├── signal_derivation.py # Infer signals from JD
│   │       └── duplicate_apply_check.py
│   │
│   ├── career_ops/
│   │   ├── runner.py                # Orquestación skills + DB
│   │   ├── scan_service.py          # Scan validate + crawl async
│   │   ├── context.py               # Helpers job/profile text
│   │   ├── skills/                  # Una skill por archivo
│   │   │   ├── profile.py, triage.py, evaluate.py
│   │   │   ├── tailor.py, apply.py, research.py
│   │   │   ├── outreach.py, compare.py
│   │   └── prompts/                 # Referencias MIT (.md)
│   │
│   ├── llm/openrouter_client.py     # Cliente OpenRouter
│   │
│   ├── connectors/
│   │   ├── base.py, registry.py, types.py
│   │   ├── greenhouse/, lever/, ashby/
│   │   ├── remotive/, arbeitnow/
│   │   ├── jobspy/, usajobs/
│   │   └── mock_data/sample_jobs.json
│   │
│   ├── embeddings/provider.py       # BGE-M3 encode
│   │
│   ├── workers/
│   │   ├── celery_app.py
│   │   ├── tasks_search.py          # execute_search_task
│   │   ├── tasks_ingestion.py       # crawl_ats_task, crawl_company_task
│   │   └── tasks_career_ops.py      # evaluate/triage/tailor/research
│   │
│   └── utils/
│       ├── enums.py                 # SearchStatus, RemoteType, ...
│       ├── fingerprint.py           # canonical_fingerprint
│       ├── text_clean.py
│       └── country_codes.py
│
├── scripts/
│   ├── init_db.py                   # create_all + vector ext
│   ├── seed.py                      # kanban + empresas YAML
│   └── validate_slugs.py            # CLI bulk validate
│
├── tests/
│   ├── unit/                        # test_career_ops, test_crm, ...
│   └── integration/                 # conftest, real connectors
│
├── data/
│   ├── target_companies.yaml
│   ├── target_companies_real_2026_06.yaml
│   └── role_synonyms.yaml
│
├── alembic/                         # Existe pero NO activo en runtime
│   └── versions/001_initial.py
│
├── requirements.txt
└── pyproject.toml
```

## Frontend — `frontend/`

```
frontend/
├── src/
│   ├── app/
│   │   ├── layout.tsx               # Nav global
│   │   ├── page.tsx                 # / — búsqueda principal
│   │   ├── companies/page.tsx       # Gestión empresas + scan
│   │   ├── pipeline/page.tsx        # Kanban CRM
│   │   ├── profile/page.tsx         # Perfil CV
│   │   └── compare/page.tsx         # Comparar jobs
│   │
│   ├── components/
│   │   ├── career-ops/
│   │   │   ├── JobActionsPanel.tsx  # Evaluate/tailor/apply/research
│   │   │   ├── EvaluationReport.tsx
│   │   │   ├── GradeBadge.tsx
│   │   │   └── ArtifactViewer.tsx
│   │   ├── search/Filters.tsx
│   │   └── jobs/Badges.tsx
│   │
│   └── lib/
│       └── api-client.ts            # Cliente HTTP tipado — ÚNICO punto API
│
├── Dockerfile                       # vía docker/Dockerfile.frontend
├── next.config.ts
└── package.json
```

## Docker — `docker/`

```
docker/
├── Dockerfile.backend    # Python + uvicorn
└── Dockerfile.frontend   # Node build + next start
```

## Archivos de datos seed

| Archivo | Uso |
|---------|-----|
| `backend/data/target_companies.yaml` | ~250 empresas seed amplio |
| `backend/data/target_companies_real_2026_06.yaml` | Empresas verificadas research |
| `backend/data/role_synonyms.yaml` | Sinónimos para query expansion |

## Tests clave por área

| Área | Archivo test |
|------|--------------|
| Career Ops + LLM mock | `tests/unit/test_career_ops.py` |
| ATS URL discovery | `tests/unit/test_ats_discovery.py` |
| CRM events | `tests/unit/test_crm.py` |
| Company identity | `tests/unit/test_company_identity.py` |
| Keyword matching | `tests/unit/test_keyword_matching.py` |
| Signal derivation | `tests/unit/test_signal_derivation.py` |
| Pipeline real | `tests/integration/test_pipeline_real.py` |

## Dónde empezar según tarea

| Tarea | Archivos |
|-------|----------|
| Nueva búsqueda/filtro | `orchestrator.py`, `Filters.tsx`, `searches.py` |
| Nuevo conector | `connectors/{name}/`, `registry.py` |
| Fix crawl ATS | `ats_crawler.py`, `normalizer.py` |
| UI empresas | `companies/page.tsx`, `connectors.py` |
| Nueva skill IA | `career_ops/skills/`, `runner.py`, `career_ops.py` |
| CRM evento nuevo | `events.py`, `pipeline.py`, `pipeline/page.tsx` |
| Schema DB | `db/models/__init__.py`, `init_db.py` |
