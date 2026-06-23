# 04 — Módulo Career Ops (IA)

> Adaptado de [career-ops-plugin](https://github.com/andrew-shwetzer/career-ops-plugin) (MIT). Ver `../ATTRIBUTION.md`.

## Propósito

Capa de **skills generativas** sobre el índice de jobs y el CRM. Permite al usuario:

1. Parsear su CV → perfil estructurado
2. Escanear/indexar empresas objetivo
3. Triaging rápido de resultados de búsqueda
4. Evaluación profunda A–F por job
5. Adaptar CV al JD (ATS-friendly Markdown)
6. Checklist de aplicación
7. Research brief de empresa
8. Draft outreach a recruiter
9. Comparar oportunidades side-by-side
10. Stats del pipeline (track)

## Requisito operacional

```bash
# .env
OPENROUTER_API_KEY=sk-or-...
OPENROUTER_CHAT_MODEL=openai/gpt-4o-mini   # default
```

Sin key: búsqueda, CRM y crawl funcionan; endpoints `/api/career-ops/*` y `POST /api/profile` devuelven **400**.

Tras configurar: `docker compose restart backend worker`

## Arquitectura interna

```
career_ops.py (routes)
    ├── scan_service.py     → validate + crawl_company_task (Celery)
    └── runner.py           → orquestación DB + persistencia
            └── skills/
                ├── profile.py    → parse_resume
                ├── triage.py     → quick_score batch
                ├── evaluate.py   → grade A-F + sections
                ├── tailor.py     → resume Markdown
                ├── apply.py      → apply checklist
                ├── research.py   → company brief
                ├── outreach.py   → message draft
                └── compare.py    → side-by-side analysis
                    └── llm/openrouter_client.py
                    └── prompts/*.md (referencias MIT)
```

## Cliente LLM

Archivo: `backend/app/llm/openrouter_client.py`

| Función | Uso |
|---------|-----|
| `is_configured()` | Chequea OPENROUTER_API_KEY |
| `complete(messages, ...)` | Chat completion texto |
| `complete_json(messages, schema_hint)` | Respuesta JSON parseada |

Modelo configurable vía `OPENROUTER_CHAT_MODEL`.

## Prompts de referencia

Carpeta: `backend/app/career_ops/prompts/`

| Archivo | Contenido |
|---------|-----------|
| `scoring-rubric.md` | Rúbrica evaluación 1–5 → grade A–F |
| `archetypes.md` | Arquetipos de rol (Sales, Eng, etc.) |
| `profile-schema.md` | Schema JSON del CV parseado |
| `ats-rules.md` | Reglas formato CV ATS |
| `states.md` | Estados del pipeline career-ops |

Cargados por `prompts/__init__.py` → inyectados en system prompts de skills.

## Skills — detalle

### profile (`skills/profile.py`)
- **Input:** texto CV crudo
- **Output:** `{ structured, archetype, target_roles, name }`
- **Persiste:** `UserProfile` (singleton)
- **UI:** `/profile`

### scan (`scan_service.py`)
- **No usa LLM** — wrapper de discover + validate + crawl async
- **Flujo:** valida ATS → `crawl_company_task.delay()` → respuesta inmediata `{ status: "queued" }`
- **UI:** botón "Escanear" en `/companies`

### triage (`skills/triage.py`)
- **Input:** jobs de una búsqueda o lista de job_ids
- **Output:** quick_score 0–5, recommendation (evaluate/maybe/skip), dimensions
- **Persiste:** `TriageResult`
- **UI:** badges en tabla de búsqueda

### evaluate (`skills/evaluate.py`)
- **Input:** job text + profile summary
- **Output:** score, grade A–F, sections (background_match, positioning, gaps, ...)
- **Persiste:** `JobEvaluation`
- **UI:** panel Career Ops en job detail

### tailor (`skills/tailor.py`)
- **Input:** job + perfil + CV base opcional
- **Output:** Markdown ATS + keywords matched
- **Persiste:** `ResumeVersion` + `GeneratedArtifact`
- **Link CRM:** `resume_version_used` en pipeline item

### apply (`skills/apply.py`)
- **Input:** job o pipeline item
- **Output:** checklist Markdown (campos, links, preguntas)
- **Persiste:** `GeneratedArtifact` type=apply_checklist

### research (`skills/research.py`)
- **Input:** company_name o company_memory_id
- **Output:** brief JSON (overview, culture, hiring_signals, ...)
- **Persiste:** `CompanyResearchBrief` + enriquece `CompanyMemory`

### outreach (`skills/outreach.py`)
- **Input:** pipeline_item_id, channel, tone
- **Output:** draft mensaje
- **Persiste:** `GeneratedArtifact` type=outreach
- **Opcional:** `record_event=true` → evento `recruiter_contacted`

### compare (`skills/compare.py`)
- **Input:** 2–4 job_ids o pipeline_item_ids
- **Output:** análisis comparativo (no persiste tabla dedicada)
- **UI:** `/compare`

### track (`runner.track_stats`)
- Agregación SQL sobre pipeline — no LLM
- **UI:** stats en `/pipeline`

## Context helpers

`backend/app/career_ops/context.py`:

- `get_profile(db)` — singleton UserProfile
- `job_to_text(job)` — serializa JD para prompts
- `profile_summary(profile)` — resumen compacto para LLM
- `job_short_label(job)` — "Title @ Company"

## Tasks Celery async

Archivo: `backend/app/workers/tasks_career_ops.py`

| Task | Endpoint trigger |
|------|------------------|
| `evaluate_task` | POST evaluate async_mode=true |
| `triage_task` | POST triage async_mode=true |
| `tailor_task` | POST tailor-resume async_mode=true |
| `research_task` | POST research async_mode=true |

Patrón: task llama la misma función `runner.run_*` que el endpoint sync.

## Flujo usuario típico

```mermaid
sequenceDiagram
  participant U as Usuario
  participant P as /profile
  participant S as /companies scan
  participant B as / búsqueda
  participant CO as Career Ops

  U->>P: Pega CV
  P->>CO: POST /api/profile (parse IA)
  U->>S: Escanear Datadog
  S->>CO: POST /career-ops/scan → crawl async
  U->>B: Buscar "sales engineer"
  B->>CO: POST /career-ops/triage
  U->>CO: Evaluate job top result
  CO->>U: Grade B+, gaps, positioning
  U->>CO: Tailor resume
  U->>CO: Apply assist checklist
  U->>CO: Save to pipeline → outreach
```

## Tests

`backend/tests/unit/test_career_ops.py` — 43 tests con LLM mockeado:
- Parseo JSON del cliente
- Grading thresholds
- Runner persistence (con DB test)

```bash
make test   # CONNECTOR_MOCK_MODE=true
```

## Limitaciones MVP

| Feature career-ops-plugin | Estado V1 |
|---------------------------|-----------|
| Web search salarios | No |
| Browser autofill apply | No — checklist only |
| Multi-user profiles | No — singleton |
| Streaming LLM responses | No — respuesta completa |
| Claude Code native | Reemplazado por OpenRouter HTTP |
