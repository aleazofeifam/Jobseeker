# 03 — Referencia API REST

> Base URL: `http://localhost:8000`  
> OpenAPI interactivo: `http://localhost:8000/docs`  
> Fuente: `backend/app/api/routes/`

## Resumen por módulo

| Prefijo | Endpoints | Tags |
|---------|-----------|------|
| `/api/searches` | 3 | Búsqueda async |
| `/api/jobs` | 1 | Detalle job |
| `/api/pipeline` | 5 | CRM Kanban |
| `/api/companies/memory` | 4 | Memoria empresa |
| `/api/profile` | 3 | Perfil usuario |
| `/api/career-ops` | 14 | Skills IA |
| `/api/target-companies` | 9 | Empresas objetivo |
| `/api/connectors`, `/api/ingestion` | 3 | Sistema / crawl |

**Total: 42 endpoints** (+ health implícito vía connectors/health)

---

## Búsquedas — `/api/searches`

### `POST /api/searches`
Crea búsqueda y encola `execute_search_task`.

**Body:**
```json
{
  "query": "sales engineer remote",
  "filters": {
    "country_code": "US",
    "remote_type": "remote",
    "exclude_keywords": ["intern"],
    "personalization": true
  }
}
```

**Response:** `{ id, status: "pending", query_text, result_count: 0, created_at }`

### `GET /api/searches/{search_id}`
Polling de resultados. `status`: pending → partial → complete | failed.

**Response:** search metadata + `source_runs[]` + `results[]` (JobResponse con scores y pipeline_status).

### `GET /api/searches/{search_id}/export`
CSV plano: title, company, country_code, remote_type, eligibility_flag, score, apply_url.

---

## Jobs — `/api/jobs`

### `GET /api/jobs/{job_id}`
Detalle completo de un job del índice (descripción, salario, elegibilidad, etc.).

---

## Pipeline CRM — `/api/pipeline`

### `GET /api/pipeline`
Kanban agrupado por etapa: `{ stage: {slug, name}, items: [...] }`.

### `POST /api/pipeline/items`
Guardar job en pipeline.

**Body:** `{ job_id, stage_slug: "saved" }`

### `POST /api/pipeline/items/{item_id}/events`
Append evento. Tipos: `saved`, `applied`, `note_added`, `follow_up_scheduled`, `recruiter_contacted`, etc.

**Body:** `{ event_type, notes?, metadata?, stage_slug? }`

### `PATCH /api/pipeline/items/{item_id}/stage?stage_slug=interviewing`
Mover etapa vía evento `stage_changed`.

### `GET /api/pipeline/follow-ups`
Items con `follow_up_date <= now`.

---

## Company Memory — `/api/companies`

### `GET /api/companies/memory`
Lista todas las memorias.

### `GET /api/companies/memory/{name}`
Busca por nombre canónico o alias.

### `POST /api/companies/memory?name=Anthropic`
Crea/actualiza memoria.

**Body (CompanyMemoryUpdate):** `user_company_status`, `user_notes`, `aliases`, `sponsorship_signal`, `remote_from_abroad_signal`.

### `PATCH /api/companies/memory/{memory_id}`
Actualización parcial.

---

## Perfil — `/api/profile`

### `GET /api/profile`
Perfil singleton (null si no existe).

### `POST /api/profile`
Setup inicial — parsea CV con IA. **Requiere OPENROUTER_API_KEY.**

**Body:** `{ raw_resume, name?, extra_context? }`

### `PATCH /api/profile`
Actualiza prefs sin re-parsear CV.

---

## Career Ops — `/api/career-ops`

Todos los endpoints generativos llaman `_require_llm()` → **400** si falta `OPENROUTER_API_KEY`.

### `GET /api/career-ops/status`
`{ llm_configured: bool }`

### `POST /api/career-ops/scan`
Valida + encola crawl (no bloquea HTTP).

**Body:** `{ company_id? | company_name?, careers_url?, ats?, slug? }`

**Response:** `{ validation, crawl: { status: "queued" } }`

### `POST /api/career-ops/evaluate`
Evaluación A–F del job vs perfil.

**Body:** `{ job_id, async_mode?: false }`  
**Async:** encola `evaluate_task` → poll `GET /evaluations/{job_id}`

### `GET /api/career-ops/evaluations/{job_id}`
Última evaluación persistida (null si no hay).

### `POST /api/career-ops/triage`
Quick-score batch.

**Body:** `{ search_id? | job_ids?, limit?: 25, async_mode?: false }`

### `GET /api/career-ops/triage?search_id=...`
Resultados triage de una búsqueda.

### `POST /api/career-ops/tailor-resume`
CV adaptado al JD.

**Body:** `{ job_id, base_resume_version_id?, label?, async_mode?: false }`

### `GET /api/career-ops/resume-versions?job_id=...`
Versiones de CV generadas.

### `POST /api/career-ops/apply-assist`
Checklist de aplicación (Markdown).

**Body:** `{ job_id? | pipeline_item_id? }`

### `POST /api/career-ops/research`
Research brief de empresa.

**Body:** `{ company_name? | company_memory_id?, async_mode?: false }`

### `POST /api/career-ops/outreach`
Draft mensaje recruiter.

**Body:** `{ pipeline_item_id, channel?, tone?, contact?, record_event?: false }`

### `POST /api/career-ops/compare`
Comparación side-by-side 2–4 jobs.

**Body:** `{ job_ids?: [...], pipeline_item_ids?: [...] }`

### `GET /api/career-ops/artifacts`
Lista artefactos generados. Query: `pipeline_item_id`, `job_id`, `artifact_type`.

### `GET /api/career-ops/track/stats`
Estadísticas del pipeline (conteos por etapa, applied, etc.).

---

## Empresas objetivo — `/api/target-companies`

### `GET /api/target-companies?active_only=&verified_only=`
Lista empresas seed/creadas.

### `GET /api/target-companies/{company_id}`

### `POST /api/target-companies/discover`
Detecta ATS desde URL sin persistir.

**Body:** `{ name, careers_url?, ats?, slug? }`

### `POST /api/target-companies`
Crea empresa + auto-validate + optional crawl.

**Body:** `{ name, careers_url?, ats?, slug?, category?, hires_sales?, notes?, auto_crawl?: true }`

### `PATCH /api/target-companies/{company_id}`
Editar slug, ATS, notas, active. **API existe; UI de edición pendiente (P0).**

### `DELETE /api/target-companies/{company_id}`
Soft delete (`active=false`).

### `POST /api/target-companies/{company_id}/validate`
Valida slug contra API ATS.

### `POST /api/target-companies/{company_id}/crawl`
Crawl individual → jobs al índice.

### `POST /api/target-companies/validate`
Bulk validate empresas activas.

---

## Sistema / Ingestion

### `GET /api/connectors/health`
Estado conectores + `index_job_count` + último `IngestionRun`.

### `POST /api/ingestion/trigger?ats=`
Encola crawl ATS masivo (solo empresas `verified=true, active=true`).

### `GET /api/ingestion/status`
Último run de ingestion.

---

## Códigos de error comunes

| Código | Cuándo |
|--------|--------|
| 400 | Validación, OPENROUTER_API_KEY ausente, body inválido |
| 404 | Job/search/pipeline item/memory no encontrado |
| 500 | Error interno (revisar logs worker/backend) |

## Patrón async Career Ops

```
POST /api/career-ops/evaluate { job_id, async_mode: true }
  → { status: "queued" }
  → Celery evaluate_task
  → GET /api/career-ops/evaluations/{job_id} (poll hasta resultado)
```

Mismo patrón para triage, tailor, research.
