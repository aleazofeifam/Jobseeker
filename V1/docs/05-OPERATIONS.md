# 05 — Operaciones y troubleshooting

## Inicio rápido (Docker completo)

```bash
cd "/Users/aleazofeifam/Documents/Buscador de trabajo/V1"
cp .env.example .env          # editar OPENROUTER_API_KEY si usas Career Ops
docker compose up -d          # 6 servicios
make init-db                  # tablas + extensión vector (idempotente)
make seed                     # kanban + empresas YAML (primera vez)
```

| Servicio | URL / Puerto |
|----------|--------------|
| Frontend | http://localhost:3000 |
| API | http://localhost:8000 |
| Swagger | http://localhost:8000/docs |
| Postgres | localhost:5433 |
| Redis | localhost:6380 |

## Desarrollo local (sin Docker para backend)

```bash
make docker-up     # solo postgres + redis
make setup         # pip install
make init-db && make seed
make backend       # terminal 1 — uvicorn :8000
make worker        # terminal 2 — Celery
make frontend      # terminal 3 — next dev :3000
```

**Recomendado para embeddings:** worker nativo Mac con MPS (`EMBEDDING_WORKER_MODE=native`).

## Variables de entorno (.env)

| Variable | Default | Descripción |
|----------|---------|-------------|
| `DATABASE_URL` | postgresql://... | Postgres (5433 en Docker) |
| `REDIS_URL` | redis://... | Celery broker (6380 en Docker) |
| `NEXT_PUBLIC_API_URL` | http://localhost:8000 | Frontend → API |
| `CORS_ORIGINS` | http://localhost:3000 | CORS FastAPI |
| `OPENROUTER_API_KEY` | (vacío) | **Requerido para Career Ops IA** |
| `OPENROUTER_CHAT_MODEL` | openai/gpt-4o-mini | Modelo chat |
| `EMBEDDING_MODEL` | BAAI/bge-m3 | Modelo embeddings |
| `EMBEDDING_DIMENSION` | 1024 | Dimensión pgvector |
| `CONNECTOR_MOCK_MODE` | true en .example | false = APIs reales |
| `ENABLE_*` | ver .env.example | Toggle conectores |
| `CELERY_BEAT_ATS_HOURS` | 12 | Crawl ATS programado |
| `ATS_THROTTLE_MS` | 2000 | Delay entre requests ATS |

## Comandos Make

```bash
make init-db      # create_all tablas
make seed         # kanban + empresas
make validate     # validar slugs (CLI)
make test         # pytest unit (mock mode)
make backup       # pg_dump → ./backups/
make restore FILE=backups/archivo.sql
```

## Persistencia de datos

```
./data/postgres/   # BD principal — NO borrar si quieres conservar datos
./data/redis/      # Cola Celery
./backups/         # SQL dumps manuales
```

| Comando | ¿Conserva datos? |
|---------|------------------|
| `docker compose stop` | Sí |
| `docker compose down` | Sí (bind mounts) |
| Borrar `./data/` | **No** — pierde todo |

Backup existente de referencia: `./backups/jobsearch_20260621_173733.sql`

## Health checks

```bash
curl http://localhost:8000/api/connectors/health
curl http://localhost:8000/api/career-ops/status
curl http://localhost:8000/api/ingestion/status
```

Esperado en health: `index_job_count` > 0 tras crawl/seed.

## Flujo operacional recomendado

1. `docker compose up -d`
2. `make init-db` (tras cambios de modelos)
3. UI `/companies` → **Validar todo** → **Sincronizar todo**
4. O vía API:
   ```bash
   curl -X POST http://localhost:8000/api/target-companies/validate
   curl -X POST http://localhost:8000/api/ingestion/trigger
   ```
5. Buscar en `/` — primera búsqueda puede tardar 2–3 min (embeddings CPU)

## Rebuild frontend (Docker)

El contenedor frontend **no tiene hot-reload**. Tras cambios en `frontend/`:

```bash
docker compose build frontend && docker compose up -d frontend
```

## Troubleshooting

### Career Ops devuelve 400 "OPENROUTER_API_KEY no configurada"

1. Añadir key en `.env`
2. `docker compose restart backend worker`
3. Verificar: `curl localhost:8000/api/career-ops/status`

### Búsqueda stuck en `partial` o worker SIGKILL (OOM)

**Causa:** Embeddings BGE-M3 en Docker CPU consumen mucha RAM.

**Fixes aplicados en codebase:**
- Cap `MAX_EMBED=75` jobs en `orchestrator.py`
- Batches de 16 en `embeddings/provider.py`
- Texto truncado para embedding
- Status `failed` con error_summary si falla

**Mitigaciones:**
- Reducir query/filtros para menos candidatos
- Aumentar memoria Docker (Settings → Resources)
- Usar worker nativo Mac para embeddings

### Crawl falla por `location_raw` demasiado largo

**Fix:** `_clamp_str` en `normalizer.py` trunca a 512 chars.

### Scan HTTP bloqueaba 2+ minutos

**Fix:** `scan_service.py` encola `crawl_company_task.delay()` — respuesta inmediata.

### Un job malo aborta crawl completo

**Fix:** try/except por job en `ats_crawler.py`.

### Frontend `/profile` o `/compare` 404

Rebuild frontend Docker (ver arriba).

### Embeddings fallan silenciosamente en crawl

**Fix:** try/except en upsert embedding en `ats_crawler.py` — job se guarda sin vector.

### Tests

```bash
make test                                    # unit, sin red
cd backend && pytest -m integration          # requiere red
```

## Logs

```bash
docker compose logs -f backend
docker compose logs -f worker
docker compose logs -f frontend
```

## Cierre de sesión

```bash
docker compose down           # conserva ./data/
make backup                   # opcional pero recomendado
```
