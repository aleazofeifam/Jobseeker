# 00 — Visión general del proyecto

## Qué es

**Buscador de Empleo V1** es una aplicación **local-first** para buscar trabajo en USA y Europa. Combina:

1. **Motor de búsqueda semántico** — embeddings locales (BGE-M3, 1024d) + pgvector + conectores live.
2. **CRM personal** — pipeline Kanban, eventos append-only, memoria por empresa.
3. **Career Ops (IA)** — evaluación A–F, triage, CV adaptado, research, outreach, comparación (vía OpenRouter).

Es un **single-user MVP**: no hay autenticación multi-usuario. Todos los datos viven en `./data/` del repo.

## Stack tecnológico

| Capa | Tecnología | Ubicación |
|------|------------|-----------|
| Frontend | Next.js 15, TypeScript, Tailwind | `frontend/` |
| API | FastAPI, Pydantic v2 | `backend/app/` |
| ORM | SQLAlchemy 2.x | `backend/app/db/` |
| Cola async | Celery + Redis | `backend/app/workers/` |
| Base de datos | PostgreSQL 16 + pgvector | Docker `postgres` |
| Embeddings | sentence-transformers BAAI/bge-m3 | `backend/app/embeddings/` |
| LLM (Career Ops) | OpenRouter chat completions | `backend/app/llm/` |
| Contenedores | Docker Compose (6 servicios) | `docker-compose.yml` |

## Servicios Docker

```
postgres  → pgvector, puerto 5433, datos en ./data/postgres
redis     → broker Celery, puerto 6380, datos en ./data/redis
backend   → uvicorn :8000
worker    → Celery worker (búsquedas, crawl, Career Ops async)
beat      → Celery beat (crawl ATS cada 12h por default)
frontend  → Next.js :3000 (build en imagen Docker, no hot-reload)
```

## Flujos principales del usuario

### Flujo A — Búsqueda de empleo

```
Usuario escribe query en /
    → POST /api/searches
    → Celery execute_search_task
        → Consulta índice local (jobs + pgvector)
        → Consulta Remotive + Arbeitnow en vivo
        → Dedupe + embed + rank + personalización CRM
    → GET /api/searches/{id} (polling)
    → Tabla de resultados con sort, badges, triage IA
```

### Flujo B — Empresas objetivo (ATS)

```
Usuario agrega empresa en /companies
    → discover ATS (Greenhouse/Lever/Ashby)
    → validate slug contra API del ATS
    → crawl → jobs en índice local
    → Disponibles en próxima búsqueda
```

### Flujo C — CRM / Pipeline

```
Usuario guarda job → POST /api/pipeline/items
    → frozen_snapshot (copia inmutable del job)
    → Eventos append-only (applied, note, follow-up...)
    → Proyección a etapa Kanban
Usuario gestiona en /pipeline (Kanban + stats + outreach)
```

### Flujo D — Career Ops (requiere OPENROUTER_API_KEY)

```
/profile     → pegar CV → parseo IA → UserProfile
/companies   → Escanear empresa → indexar jobs
/              → Triage IA → Evaluate → Tailor / Apply / Research
/pipeline      → Outreach, track stats
/compare       → Comparar 2–4 oportunidades side-by-side
```

## Páginas frontend

| Ruta | Archivo | Función |
|------|---------|---------|
| `/` | `frontend/src/app/page.tsx` | Búsqueda, resultados, panel Career Ops |
| `/companies` | `frontend/src/app/companies/page.tsx` | CRUD empresas, validar, crawl, escanear |
| `/pipeline` | `frontend/src/app/pipeline/page.tsx` | Kanban CRM, stats, outreach |
| `/profile` | `frontend/src/app/profile/page.tsx` | Perfil + parseo CV |
| `/compare` | `frontend/src/app/compare/page.tsx` | Comparación de oportunidades |

Cliente API unificado: `frontend/src/lib/api-client.ts`.

## Fuentes de datos (conectores)

| Conector | Modo | Cuándo se usa |
|----------|------|---------------|
| Greenhouse | Crawl ATS programado | Beat + manual; empresas verificadas |
| Lever | Crawl ATS | Idem |
| Ashby | Crawl ATS | Idem |
| Remotive | On-demand en búsqueda | Cada POST /api/searches |
| Arbeitnow | On-demand en búsqueda | Cada POST /api/searches |
| JobSpy | Best-effort (off) | Opt-in ENABLE_JOBSPY |
| USAJOBS | Gov US (off) | Requiere USAJOBS_API_KEY |
| Índice local | DB `jobs` | Siempre en búsqueda |

## Conceptos clave (ver 06-GLOSSARY.md)

- **canonical_fingerprint** — identidad estable de un job para CRM.
- **frozen_snapshot** — copia del job al guardarlo en pipeline; no depende del índice vivo.
- **final_score vs personalized_score** — relevancia pura vs ajustes por memoria de empresa.
- **verified (TargetCompany)** — slug ATS validado; solo empresas verified entran al crawl masivo.

## Límites explícitos del MVP

| Capacidad | Estado |
|-----------|--------|
| Multi-usuario / auth | No implementado |
| Autofill formularios web | No — apply-assist es checklist copy-paste |
| Indeed / LinkedIn scraping | Fuera de scope |
| Embeddings MPS en Docker | No — CPU lento; worker nativo Mac recomendado |
| Alembic migrations activas | No — se usa `create_all` via `make init-db` |
| Web search salarios en vivo | No en Career Ops MVP |

## Relación con V2

Existe una carpeta `V2/` en el repo padre con UI y stack alternativos. **V1 es la versión activa** documentada aquí. No mezclar cambios entre V1 y V2 sin confirmación explícita.

## Atribución Career Ops

El módulo Career Ops adapta [career-ops-plugin](https://github.com/andrew-shwetzer/career-ops-plugin) (MIT). Ver `../ATTRIBUTION.md`.
