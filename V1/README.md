# Job Search CRM — USA + Europa

Web app local-first para buscar empleo en USA y Europa con motor semántico, elegibilidad geográfica, deduplicación multi-fuente y **CRM personal** (Kanban, pipeline, memoria por empresa).

## Documentación

Documentación completa para desarrolladores y LLMs en **[`docs/`](./docs/README.md)**:

| Documento | Contenido |
|-----------|-----------|
| [docs/README.md](./docs/README.md) | Índice maestro — **empezar aquí** |
| [docs/00-OVERVIEW.md](./docs/00-OVERVIEW.md) | Visión, stack, flujos |
| [docs/GAP-MASTER.md](./docs/GAP-MASTER.md) | Gaps abiertos y plan de continuidad |
| [docs/03-API-REFERENCE.md](./docs/03-API-REFERENCE.md) | Referencia REST |
| [docs/adr/](./docs/adr/) | Architecture Decision Records |

## Stack

- **Backend:** Python FastAPI + SQLAlchemy + Celery + Redis + pgvector
- **Frontend:** Next.js + TypeScript + Tailwind
- **Embeddings:** locales (`BAAI/bge-m3`, 1024d) — worker nativo Mac con MPS recomendado
- **Conectores:** Greenhouse, Lever, Ashby (crawl programado), Remotive, Arbeitnow (on-demand), JobSpy (best-effort, off por default), USAJOBS (opcional, requiere `USAJOBS_API_KEY`)

## Inicio rápido

```bash
cp .env.example .env
make docker-up          # postgres + redis
make setup              # pip install backend
make init-db            # crear tablas + extensión vector
make seed               # kanban stages + empresas desde YAML
make backend            # API :8000
make worker             # Celery worker (otra terminal)
make frontend           # UI :3000
```

### Persistencia local

Las búsquedas (con fechas, links, scores, empresas y pipeline) se guardan en PostgreSQL en una **ruta local del repo**:

- `./data/postgres` — base de datos (búsquedas, jobs, resultados, CRM)
- `./data/redis` — cola de Celery (appendonly)

Comportamiento al apagar Docker:

| Comando | ¿Se conservan los datos? |
|---------|--------------------------|
| `docker compose stop` | Sí |
| `docker compose down` | Sí (viven en `./data/`) |
| `docker compose down -v` | Sí también (ya no usa volúmenes anónimos; los datos están en `./data/`) |
| Borrar la carpeta `./data/` | No — eso sí elimina todo |

Respaldo y restauración:

```bash
make backup                              # crea ./backups/jobsearch_<fecha>.sql
make restore FILE=backups/jobsearch_X.sql
```

`./data/` y `./backups/` están en `.gitignore`. Para mover el proyecto a otra máquina, copia la carpeta `./data/` (o usa un backup SQL).

### Datos reales vs mock

- **`CONNECTOR_MOCK_MODE=false`** (default actual): usa APIs reales. Las búsquedas consultan el índice local (poblado por el crawl ATS) + Remotive y Arbeitnow en vivo, que devuelven empleos reales de inmediato.
- **`CONNECTOR_MOCK_MODE=true`**: usa fixtures locales (sin red), útil para desarrollo offline y tests.
- Para poblar el índice con empleos de ATS (Greenhouse/Lever/Ashby): validar empresas y disparar el crawl (`POST /api/ingestion/trigger`). El crawl corre en background (Celery) y calcula embeddings al ingerir.

### Tests

```bash
make test                      # unit (sin red)
cd backend && pytest -m integration   # integración contra APIs reales (requiere red)
```

Los tests de integración se auto-saltan si no hay red.

## YAML de empresas

Dos archivos en `backend/data/` (copiados desde la raíz de V1):

- `target_companies.yaml` — seed amplio (~180+ empresas)
- `target_companies_real_2026_06.yaml` — empresas verificadas en research 2026-06

El seed deduplica por `(name, slug)` y marca `verified=false` hasta correr validación:

```bash
make validate
# o POST /api/target-companies/validate
```

## Arquitectura clave

1. **Crawl ATS programado** (Celery beat) → índice local con embeddings
2. **Búsquedas** consultan índice + pgvector + Remotive/Arbeitnow en vivo
3. **`canonical_fingerprint`** — identidad estable del job para CRM
4. **`frozen_snapshot`** — items trackeados no dependen del índice vivo
5. **`application_events`** — fuente de verdad append-only del pipeline

## API principal

| Endpoint | Descripción |
|----------|-------------|
| `POST /api/searches` | Nueva búsqueda async |
| `GET /api/searches/{id}` | Resultados + progreso por fuente |
| `GET /api/searches/{id}/export` | Export CSV |
| `GET /api/pipeline` | Tablero Kanban |
| `POST /api/pipeline/items` | Guardar job (frozen snapshot) |
| `POST /api/pipeline/items/{id}/events` | Evento (applied, note, follow-up, archive) |
| `PATCH /api/pipeline/items/{id}/stage` | Mover de etapa |
| `GET /api/pipeline/follow-ups` | Follow-ups vencidos |
| `GET/POST/PATCH /api/companies/memory` | Memoria por empresa + señales |
| `POST /api/ingestion/trigger` | Crawl ATS manual |
| `GET /api/connectors/health` | Salud conectores |
| `GET/POST/PATCH /api/profile` | Perfil del usuario (parseo de CV con IA, preferencias) |
| `POST /api/career-ops/scan` | Descubrir + validar + crawl de una empresa en un paso |
| `POST /api/career-ops/triage` | Quick-score de fit sobre resultados de una búsqueda |
| `POST /api/career-ops/evaluate` | Evaluación A–F (1.0–5.0) de un job |
| `POST /api/career-ops/tailor-resume` | CV adaptado al job (ATS) |
| `POST /api/career-ops/apply-assist` | Checklist + respuestas de aplicación |
| `POST /api/career-ops/research` | Brief de inteligencia de empresa |
| `POST /api/career-ops/outreach` | Borrador de mensaje a recruiter/hiring manager |
| `POST /api/career-ops/compare` | Comparación side-by-side de 2–4 jobs |
| `GET /api/career-ops/track/stats` | Métricas del pipeline |

## Career Ops (módulo IA)

Integra las 9 capacidades del [career-ops-plugin](https://github.com/andrew-shwetzer/career-ops-plugin)
(MIT) como módulo nativo sobre FastAPI + Next.js, usando OpenRouter para las skills
generativas y reutilizando el motor de búsqueda y el CRM existentes. Ver
[`ATTRIBUTION.md`](ATTRIBUTION.md).

Flujo end-to-end: **Perfil** (`/profile`, pega tu CV) → **Scan** (`/companies`, botón
Escanear) → **Búsqueda** semántica → **Triage IA** (quick-score en la tabla de
resultados) → **Evaluar** A–F y **CV adaptado** / **Aplicación** / **Research** (panel
de detalle del job) → **Pipeline** (stats + outreach) → **Comparar** (`/compare`).

- Las referencias del plugin (rúbrico, arquetipos, esquema de perfil, reglas ATS,
  estados) están portadas en `backend/app/career_ops/prompts/`.
- Cada skill tiene un endpoint síncrono y, para las lentas (evaluate, triage, tailor,
  research), una variante async vía Celery (`async_mode: true`) cuyos resultados se
  consultan con los `GET` correspondientes.
- **Requiere `OPENROUTER_API_KEY`** en `.env`. Sin la key, los endpoints
  `/api/career-ops/*` devuelven 400 con un mensaje claro y el resto de la app sigue
  funcionando.

## CRM y señales

- **Identidad durable:** `canonical_fingerprint` ancla los items del pipeline; la reconciliación tras re-dedup nunca deja items huérfanos.
- **Eventos como fuente de verdad:** `application_events` (append-only) proyecta el estado del item.
- **Memoria por empresa:** identidad canónica con aliases (`Anthropic`, `Anthropic PBC`, `Anthropic, Inc.` → misma empresa).
- **Señales auto-derivadas:** si la mayoría de vacantes de una empresa son `US only`, se infiere `remote_from_abroad_signal=negative` (origen `inferred`); las señales puestas por el usuario nunca se sobreescriben.
- **Personalización transparente:** `final_score` es relevancia pura; los ajustes por memoria se aplican en una capa aparte con toggle y se muestran en la UI.

## Limitaciones conocidas

- **JobSpy:** best-effort, puede fallar por bloqueos; no depender
- **Slugs ATS:** hipótesis hasta `validate_slugs.py`
- **MPS:** no disponible en Docker Linux; usar worker embeddings nativo en Mac
- **Indeed/LinkedIn MCP/RapidAPI:** fuera del MVP
- **GDPR:** `recruiter_name/email` solo locales; revisar antes de multiusuario/cloud

## Tests

```bash
make test
```

## Estructura

```
V1/
├── docs/             # Documentación (overview, API, GAP, ADRs)
├── backend/          # FastAPI + conectores + pipeline + CRM
├── frontend/         # Next.js UI
├── docker/           # Dockerfiles
├── docker-compose.yml
├── target_companies*.yaml  # originales (copia en backend/data/)
├── GAP_MASTER.md     # Puntero a docs/GAP-MASTER.md
└── Makefile
```
