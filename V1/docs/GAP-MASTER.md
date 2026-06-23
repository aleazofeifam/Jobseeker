# GAP Master — Buscador de Empleo V1

> **Fuente de verdad:** este archivo (`docs/GAP-MASTER.md`)  
> Última actualización: **2026-06-22**  
> Copia raíz: `../GAP_MASTER.md` (puntero)

Documento de continuidad para humanos y LLMs. Resume estado, bugs corregidos, gaps abiertos y plan de próxima sesión.

---

## Cómo retomar

```bash
cd "/Users/aleazofeifam/Documents/Buscador de trabajo/V1"
docker compose up -d
make init-db                  # idempotente — crea tablas Career Ops si faltan
# UI: http://localhost:3000  |  API: http://localhost:8000/docs
make test
```

**Career Ops IA:** definir `OPENROUTER_API_KEY` en `.env` → `docker compose restart backend worker`.

**Docs completas:** leer `docs/README.md` → `00-OVERVIEW.md` → `GAP-MASTER.md`.

Backup: `./backups/jobsearch_20260621_173733.sql`

---

## Estado verificado (sesión pruebas reales)

### Infra
- [x] Docker Compose 6 servicios con persistencia `./data/`
- [x] Health OK — índice ~1168 jobs tras crawl Datadog
- [x] Frontend: `/`, `/profile`, `/compare`, `/companies`, `/pipeline` → HTTP 200

### Pruebas ejecutadas
- [x] Scan Datadog: validate OK → crawl async → ~400 jobs importados
- [x] Búsqueda `"sales engineer"`: complete, 75 resultados (~2–3 min Docker CPU)
- [x] Track stats, pipeline endpoints OK
- [x] Evaluate/profile sin OPENROUTER → 400 esperado

### Bloqueador operacional
- [ ] **`OPENROUTER_API_KEY` vacía** — skills IA inactivas hasta configurar

---

## Bugs corregidos (2026-06-22)

| Bug | Fix | Archivo(s) |
|-----|-----|------------|
| `location_raw` > 512 chars crasheaba crawl | Truncado `_clamp_str` | `pipeline/normalizer.py` |
| Scan HTTP bloqueaba 2+ min | Crawl vía Celery async | `career_ops/scan_service.py`, `tasks_ingestion.py` |
| Un job malo tumba crawl | try/except por job | `pipeline/ingestion/ats_crawler.py` |
| Búsqueda stuck partial 0 (worker OOM) | Cap 75 embed, batches 16, failed status | `orchestrator.py`, `embeddings/provider.py`, `tasks_search.py` |
| `/profile`, `/compare` 404 Docker | Rebuild frontend + fix ESLint | `profile/page.tsx`, `EvaluationReport.tsx` |
| Embeddings crawl fallan silencioso | try/except upsert embedding | `ats_crawler.py` |

---

## Completado (histórico)

### Motor de búsqueda
- [x] Async Celery + filtros + badges elegibilidad + personalización CRM
- [x] Dedupe, keyword matching, sort tabla

### CRM / Pipeline
- [x] Kanban + eventos + frozen snapshots + follow-ups
- [x] Company memory API

### Empresas objetivo
- [x] ATS discovery (Greenhouse/Lever/Ashby)
- [x] CRUD API + validate + crawl individual/bulk
- [x] UI `/companies` — agregar, validar todo, sincronizar todo, escanear, desactivar

### Career Ops (módulo IA completo)
- [x] OpenRouter client + prompts MIT portados
- [x] Modelos: UserProfile, ResumeVersion, JobEvaluation, TriageResult, GeneratedArtifact, CompanyResearchBrief
- [x] Skills: scan, triage, evaluate, tailor, apply, research, outreach, compare, track
- [x] Celery async + polling UI
- [x] Páginas `/profile`, `/compare`; panel Career Ops en búsqueda y pipeline
- [x] 43 unit tests (`test_career_ops.py`)

### Docs (esta sesión)
- [x] Carpeta `docs/` con overview, architecture, data model, API, Career Ops, ops, glossary, file map, conventions, ADRs

---

## Gaps abiertos (priorizados)

### P0 — Impacto inmediato

| # | Gap | Archivos clave |
|---|-----|----------------|
| 1 | ~~Validar empresas bulk~~ ✅ | `companies/page.tsx` |
| 2 | ~~Crawl ATS completo~~ ✅ | `companies/page.tsx` |
| 3 | **UI edición de empresa** | PATCH existe; falta modal editar slug/URL/ATS |
| 4 | ~~README~~ ✅ | `README.md`, `docs/` |

### P1 — CRM y UX

| # | Gap | Archivos clave |
|---|-----|----------------|
| 5 | **UI company memory** | `company_memory.py`, nuevo panel UI |
| 6 | **Vincular target_companies ↔ company_memory** | `company_identity.py`, modelos |
| 7 | **Panel job detail mejorado** | `page.tsx` |
| 8 | **Export CSV desde UI** | endpoint existe; falta botón |
| 9 | **Drag-and-drop Kanban** | `pipeline/page.tsx` |

### P2 — Robustez

| # | Gap | Notas |
|---|-----|-------|
| 10 | Re-validación programada | Celery beat + `last_validated_at` |
| 11 | Política fallo validate más suave | backoff vs desactivar |
| 12 | Campos YAML ricos no persistidos | job_board_url, geo_focus |
| 13 | Import bulk YAML/CSV | `POST /target-companies/import` |
| 14 | Tests API empresas integración | `tests/integration/` |
| 15 | UNIQUE (ats, slug) en DB | migración Alembic |

### P3 — Performance y fuentes

| # | Gap |
|---|-----|
| 16 | Embeddings MPS worker nativo Mac |
| 17 | JobSpy opt-in |
| 18 | USAJOBS con API key |
| 19 | Empresas sin ATS público |
| 20 | Auth multi-usuario |

---

## Plan próxima sesión

### Bloque A — Operacional (15 min)
1. Configurar `OPENROUTER_API_KEY`
2. Probar evaluate + triage en job real
3. `make backup`

### Bloque B — P0 UX empresas (45 min)
4. Modal editar empresa (PATCH existente)
5. Mostrar `last_validated_at` + link job board

### Bloque C — P1 CRM (45 min)
6. Panel company memory
7. Botón export CSV en búsqueda

---

## Mapa rutas UI

| Ruta | Estado |
|------|--------|
| `/` | ✅ búsqueda + triage + Career Ops panel |
| `/pipeline` | ✅ Kanban + stats + outreach |
| `/companies` | ✅ CRUD parcial + scan/validate/sync |
| `/profile` | ✅ CV parse |
| `/compare` | ✅ side-by-side |
| `/companies/memory` | ❌ P1 |

---

## Comandos útiles

```bash
curl http://localhost:8000/api/connectors/health
curl http://localhost:8000/api/career-ops/status
curl -X POST http://localhost:8000/api/target-companies/validate
curl -X POST http://localhost:8000/api/ingestion/trigger
docker compose build frontend && docker compose up -d frontend  # tras cambios UI
make backup
```

---

## Notas arquitectura

- Búsquedas leen índice `jobs`, no `target_companies` directamente.
- Pipeline usa `frozen_snapshot` — independiente del índice vivo.
- **V1 activo** — V2 es fork experimental en repo padre.
- Schema: `make init-db` (create_all), no Alembic activo.

---

## Checklist cierre sesión

- [ ] OPENROUTER_API_KEY configurada (si se usó IA)
- [ ] `make backup` opcional
- [ ] Actualizar este GAP si cambia estado
