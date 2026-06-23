# GAP Master — Buscador de Empleo V1

> Última actualización: **2026-06-22**  
> Servicios: **apagados** (`docker compose down` en V1)  
> Datos: **conservados** en `./data/postgres` y `./data/redis`

Documento de continuidad para retomar el proyecto. Resume qué está hecho, qué falta y el orden recomendado de implementación.

---

## Cómo retomar

```bash
cd "/Users/aleazofeifam/Documents/Buscador de trabajo/V1"
docker compose up -d          # levanta postgres, redis, backend, worker, beat, frontend
make init-db                  # IMPORTANTE: crea las tablas nuevas de Career Ops (idempotente)
# UI: http://localhost:3000
# API: http://localhost:8000
make test                     # tests unitarios (sin red)
```

> Tras incorporar el módulo Career Ops, ejecuta `make init-db` una vez. Usa
> `create_all`, así que solo crea las tablas faltantes (`user_profiles`,
> `resume_versions`, `job_evaluations`, `triage_results`, `generated_artifacts`,
> `company_research_briefs`) sin tocar los datos existentes. Define
> `OPENROUTER_API_KEY` en `.env` para las skills de IA.

Backup disponible: `./backups/jobsearch_20260621_173733.sql`

---

## Estado completado (sesión actual)

### Infra y datos
- [x] Docker Compose con persistencia local (`./data/postgres`, `./data/redis`)
- [x] `make backup` / `make restore`
- [x] `CONNECTOR_MOCK_MODE=false` — APIs reales activas
- [x] ~250 empresas seed desde YAML; búsquedas reales funcionando (Remotive + Arbeitnow + índice local)

### Motor de búsqueda
- [x] Búsqueda async con filtros, badges de elegibilidad, personalización por company memory
- [x] Fix keyword matching (tokens, no query completa)
- [x] Fix dedupe tz-naive vs tz-aware
- [x] Sort en tabla: dropdown + headers clicables (Score, Empresa) con asc/desc

### CRM / Pipeline
- [x] Kanban pipeline con eventos, follow-ups, frozen snapshots
- [x] Company memory API (backend) + señales inferidas

### Empresas objetivo (nuevo)
- [x] Detección ATS desde URL (Greenhouse, Lever global/EU, Ashby)
- [x] Validación automática al crear/actualizar
- [x] Crawl por empresa individual (`POST /target-companies/{id}/crawl`)
- [x] CRUD API: discover, create, patch, delete (soft), validate
- [x] UI `/companies` — agregar, detectar, validar, sincronizar, desactivar

### Career Ops — módulo IA (nuevo, 2026-06-22)
Integración completa de [career-ops-plugin](https://github.com/andrew-shwetzer/career-ops-plugin) (MIT). Ver `ATTRIBUTION.md`.
- [x] Capa LLM OpenRouter (`backend/app/llm/openrouter_client.py`) con `complete` y `complete_json`
- [x] Prompts/referencias portadas (`backend/app/career_ops/prompts/`): rúbrico, arquetipos, perfil, ATS, estados
- [x] Modelos: `UserProfile`, `ResumeVersion`, `JobEvaluation`, `TriageResult`, `GeneratedArtifact`, `CompanyResearchBrief`
- [x] Perfil: `GET/POST/PATCH /api/profile` + página `/profile` (pega CV → parseo IA)
- [x] Skills `/api/career-ops/*`: scan, triage, evaluate, tailor-resume, apply-assist, research, outreach, compare, track/stats
- [x] Tasks Celery async para evaluate/triage/tailor/research (`async_mode: true` + GETs de polling)
- [x] UI: triage + badges en búsqueda, panel Career Ops en job detail, `/compare`, stats + outreach en pipeline, botón Escanear en `/companies`
- [x] Tests unit (`test_career_ops.py`) con LLM mockeado

### Tests
- [x] ~42 tests (unit + integration markers)
- [x] `test_ats_discovery.py` — parsing de URLs careers
- [x] `test_career_ops.py` — grading + parseo JSON del cliente LLM (mock)

---

## Gaps abiertos (priorizados)

### P0 — Impacto inmediato en uso diario

| # | Gap | Por qué importa | Archivos clave |
|---|-----|-----------------|----------------|
| 1 | ~~Validar empresas seed en bulk~~ ✅ | Botón "Validar todo" en `/companies` + `POST /api/target-companies/validate` | `frontend/src/app/companies/page.tsx` |
| 2 | ~~Disparar crawl ATS completo~~ ✅ | Botón "Sincronizar todo" en `/companies` → `POST /api/ingestion/trigger` | `frontend/src/app/companies/page.tsx` |
| 3 | **UI de edición de empresa** | PATCH existe en API pero la UI solo permite agregar/desactivar; no editar slug/URL | `frontend/src/app/companies/page.tsx` |
| 4 | ~~README desactualizado~~ ✅ | Documenta empresas + módulo Career Ops | `README.md` |

### P1 — CRM y UX

| # | Gap | Por qué importa | Archivos clave |
|---|-----|-----------------|----------------|
| 5 | **UI de company memory** | API existe pero no hay pantalla para notas, aliases, señales sponsorship/remote | `backend/app/api/routes/company_memory.py`, nuevo `frontend/src/app/companies/memory` o panel en job detail |
| 6 | **Vincular target_companies ↔ company_memory** | Dos tablas desconectadas; misma empresa puede tener metadata duplicada | `backend/app/db/models/`, `company_identity.py` |
| 7 | **Panel detalle de job en búsqueda** | Mejorar vista lateral: descripción completa, apply link, guardar pipeline, memoria empresa | `frontend/src/app/page.tsx` |
| 8 | **Export CSV desde UI** | Endpoint `GET /api/searches/{id}/export` existe; falta botón en frontend | `frontend/src/app/page.tsx`, `api-client.ts` |
| 9 | **Drag-and-drop en Kanban** | Pipeline usa botones de mover etapa; plan original pedía DnD | `frontend/src/app/pipeline/page.tsx` |

### P2 — Robustez operacional

| # | Gap | Por qué importa | Archivos clave |
|---|-----|-----------------|----------------|
| 10 | **Re-validación programada** | Slugs pueden romperse; `last_validated_at` no se usa para stale refresh | Celery beat, `validation.py` |
| 11 | **Política de fallo más suave** | `validate_all` desactiva empresas al primer error; debería reintentar/backoff | `validation.py` |
| 12 | **Campos YAML ricos no persistidos** | `job_board_url`, `geo_focus`, `eligibility_notes` se pierden al seed | `seed_companies()`, modelo `TargetCompany` |
| 13 | **Import bulk (YAML/CSV)** | Agregar 50 empresas una a una es lento | nuevo endpoint `POST /target-companies/import` |
| 14 | **Tests API empresas** | CRUD/discover/crawl sin tests de integración | `backend/tests/integration/` |
| 15 | **Unique constraint DB** | Duplicados evitados solo en app; falta `(ats, slug)` UNIQUE | migración Alembic |

### P3 — Fuentes y performance

| # | Gap | Por qué importa | Archivos clave |
|---|-----|-----------------|----------------|
| 16 | **Embeddings en Mac nativo (MPS)** | Docker CPU es lento en primera corrida; worker nativo acelera crawl | `docker-compose.yml`, README worker nativo |
| 17 | **JobSpy opt-in** | Desactivado por default; ampliar cobertura US | `connectors/jobspy/`, `.env` |
| 18 | **USAJOBS** | Requiere `USAJOBS_API_KEY`; fuente gubernamental US | connector USAJOBS |
| 19 | **Empresas sin ATS público** | `official_careers_page` excluidas; requiere scraper custom | fuera de MVP |
| 20 | **Auth / multi-usuario** | MVP single-user; GDPR ya documentado para futuro cloud | — |

---

## Plan recomendado — próxima sesión

Orden sugerido (~1 sesión de trabajo):

### Bloque A — Poblar el índice (30–60 min)
1. `docker compose up -d`
2. `POST /api/target-companies/validate` (o `make validate`) — validar empresas activas
3. Revisar en `/companies` cuántas quedaron verificadas vs fallidas
4. Corregir slugs fallidos (UI edición o PATCH)
5. `POST /api/ingestion/trigger` — crawl ATS completo
6. Verificar en búsqueda que aparecen jobs de Greenhouse/Lever/Ashby

### Bloque B — UX empresas (45 min)
7. Modal/panel editar empresa (nombre, URL, ATS, slug, notas)
8. Botón “Validar todas” y “Sincronizar verificadas” en `/companies`
9. Mostrar `last_validated_at` y link al job board en tabla

### Bloque C — CRM visible (45 min)
10. Panel company memory accesible desde job detail o `/companies`
11. Editar aliases, notas, señales sponsorship/remote
12. Ver impacto en personalización de score

### Bloque D — Calidad (30 min)
13. Tests integración: discover → create → validate → crawl
14. Actualizar README con sección Empresas
15. `make backup` al cerrar sesión

---

## Comandos útiles

```bash
# Salud del sistema
curl http://localhost:8000/api/connectors/health

# Detectar ATS sin guardar
curl -X POST http://localhost:8000/api/target-companies/discover \
  -H 'Content-Type: application/json' \
  -d '{"name":"Anthropic","careers_url":"https://job-boards.greenhouse.io/anthropic"}'

# Validar todas las empresas
curl -X POST http://localhost:8000/api/target-companies/validate

# Crawl ATS
curl -X POST http://localhost:8000/api/ingestion/trigger

# Backup
make backup
```

---

## Mapa de rutas UI

| Ruta | Estado |
|------|--------|
| `/` | Búsqueda + sort + filtros + triage IA + panel Career Ops |
| `/pipeline` | Kanban CRM + stats (track) + outreach |
| `/companies` | Gestión empresas + Escanear / Validar todo / Sincronizar todo |
| `/profile` | Perfil del usuario (parseo de CV con IA) |
| `/compare` | Comparación side-by-side de oportunidades |
| `/companies/memory` | **No existe** — pendiente P1 |
| Job detail panel | ✅ con evaluar / CV / aplicación / research |

---

## Mapa API empresas (referencia rápida)

| Método | Endpoint | Estado |
|--------|----------|--------|
| GET | `/api/target-companies` | ✅ |
| GET | `/api/target-companies/{id}` | ✅ |
| POST | `/api/target-companies/discover` | ✅ |
| POST | `/api/target-companies` | ✅ auto-validate + crawl |
| PATCH | `/api/target-companies/{id}` | ✅ API only |
| DELETE | `/api/target-companies/{id}` | ✅ soft delete |
| POST | `/api/target-companies/{id}/validate` | ✅ |
| POST | `/api/target-companies/{id}/crawl` | ✅ |
| POST | `/api/target-companies/validate` | ✅ bulk |
| POST | `/api/target-companies/import` | ❌ pendiente |

---

## Notas de arquitectura

- **Búsquedas** no consultan `target_companies` directamente; leen el índice `jobs` poblado por crawl ATS + conectores live.
- **Nueva empresa** → discover → validate → crawl → jobs disponibles en próxima búsqueda.
- **Pipeline** usa `frozen_snapshot`; jobs del índice pueden cambiar sin afectar items trackeados.
- **V2** existe en paralelo (`/V2`) con UI distinta; **V1 es la versión activa** de esta sesión.

---

## Checklist al cerrar sesión

- [x] Servicios Docker apagados
- [x] Datos en `./data/` intactos
- [x] GAP Master actualizado
- [ ] Backup (opcional): `make backup`
