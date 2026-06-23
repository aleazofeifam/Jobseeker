# 02 — Modelo de datos

> Fuente: `backend/app/db/models/__init__.py`  
> Inicialización: `make init-db` → `create_all` (idempotente, crea tablas faltantes).

## Diagrama entidad-relación (simplificado)

```mermaid
erDiagram
  searches ||--o{ search_results : has
  searches ||--o{ search_source_runs : has
  jobs ||--o{ search_results : appears_in
  jobs ||--o| job_embeddings : has
  jobs ||--o{ job_source_records : has
  jobs ||--o{ job_evaluations : has
  jobs ||--o{ triage_results : has

  kanban_stages ||--o{ application_pipeline_items : contains
  application_pipeline_items ||--o{ application_events : has
  application_pipeline_items }o--|| company_memory : references
  company_memory ||--o{ company_research_briefs : has

  target_companies }|..|{ jobs : "crawl populates index"

  user_profiles ||--o{ resume_versions : "via tailor"
  jobs ||--o{ resume_versions : source_job
  application_pipeline_items ||--o{ generated_artifacts : has
```

## Tablas core — búsqueda e índice

### `searches`
| Campo | Tipo | Notas |
|-------|------|-------|
| id | UUID PK | |
| query_text | Text | Query del usuario |
| filters | JSONB | country_code, remote_type, personalization, exclude_keywords |
| expanded_keywords | JSONB | Keywords expandidos por query_expansion |
| status | String | pending → partial → complete / failed |
| result_count | Int | |
| error_summary | Text | Si status=failed |

### `search_results`
| Campo | Tipo | Notas |
|-------|------|-------|
| search_id | FK searches | |
| job_id | FK jobs | |
| final_score | Float | Score semántico puro |
| personalized_score | Float | Tras ajustes CRM |
| personalization_adjustments | JSONB | [{reason, delta}] |
| rank_position | Int | Orden en resultados |

### `jobs` (índice principal)
| Campo | Tipo | Notas |
|-------|------|-------|
| canonical_fingerprint | String(64) | **Clave CRM** — hash estable company+title+location |
| duplicate_group_id | String(64) | Grupo dedupe |
| title, company | String | title max 512, company max 256 |
| location_raw | String(512) | **Truncado en normalizer** si excede |
| remote_type | String | remote/hybrid/onsite/unknown |
| remote_scope | String | worldwide/region_eu/us_only/... |
| eligibility_flag | String | accessible/us_only/eu_auth_required/... |
| salary_min/max | Float | |
| description_clean | Text | HTML stripped |
| final_score | Float | Último score calculado |
| is_stale | Boolean | |
| source | String | greenhouse/lever/remotive/... |

### `job_embeddings`
| Campo | Tipo | Notas |
|-------|------|-------|
| job_id | FK jobs UNIQUE | |
| model | String | BAAI/bge-m3 |
| vector | Vector(1024) | pgvector |

## Tablas CRM

### `kanban_stages`
Slugs: `saved`, `interested`, `applied`, `recruiter-contacted`, `interviewing`, `take-home-assessment`, `offer`, `rejected`, `not-relevant`, `archived`.

### `application_pipeline_items`
| Campo | Tipo | Notas |
|-------|------|-------|
| canonical_fingerprint | String(64) | Enlace al job |
| canonical_job_id | FK jobs | Nullable |
| company_memory_id | FK company_memory | |
| kanban_stage_id | FK kanban_stages | Proyectado desde eventos |
| frozen_snapshot | JSONB | **Inmutable** — title, company, apply_url, etc. |
| applied_at | DateTime | |
| follow_up_date | DateTime | |
| resume_version_used | String(128) | Poblado por tailor-resume |

### `application_events`
| Campo | Tipo | Notas |
|-------|------|-------|
| event_type | String | saved, applied, note_added, stage_changed, ... |
| metadata | JSONB | ej. follow_up_date en follow_up_scheduled |

### `company_memory`
| Campo | Tipo | Notas |
|-------|------|-------|
| canonical_company_name | String UNIQUE | Clave canónica |
| aliases | JSONB | ["Anthropic", "Anthropic PBC"] |
| user_company_status | String | target/avoid/favorite/neutral |
| sponsorship_signal | String | positive/negative/unknown |
| remote_from_abroad_signal | String | positive/negative/unknown |
| *_signal_source | String | user / inferred |

## Tablas empresas objetivo

### `target_companies`
| Campo | Tipo | Notas |
|-------|------|-------|
| name | String | |
| ats | String | greenhouse/lever/ashby |
| slug | String | Slug del board ATS |
| verified | Boolean | **Requerido para crawl masivo** |
| active | Boolean | Soft delete = active=false |
| job_count_last_seen | Int | Tras último crawl |
| last_validated_at | DateTime | |

### `ingestion_runs`
Auditoría de crawls: source, status, jobs_ingested, errors.

## Tablas Career Ops

### `user_profiles` (singleton MVP — una fila)
| Campo | Tipo | Notas |
|-------|------|-------|
| raw_resume | Text | CV pegado |
| structured | JSONB | Schema career-ops (work_history, skills, etc.) |
| target_roles | JSONB | ["Senior AE", ...] |
| archetype | String | ej. Sales/Business Development |
| salary_min/target | Float | |

### `job_evaluations`
| Campo | Tipo | Notas |
|-------|------|-------|
| job_id | FK jobs | |
| score | Float | 1.0–5.0 |
| grade | String | A–F |
| sections | JSONB | executive_summary, background_match, positioning, ... |
| archetype | String | Detectado del JD |

### `triage_results`
| Campo | Tipo | Notas |
|-------|------|-------|
| search_id | FK searches | Nullable |
| job_id | FK jobs | |
| quick_score | Float | 0–5 |
| recommendation | String | evaluate / maybe / skip |
| dimensions | JSONB | title_fit, requirements_fit, logistics_fit |

### `resume_versions`
| Campo | Tipo | Notas |
|-------|------|-------|
| content_md | Text | CV en Markdown ATS |
| source_job_id | FK jobs | Job para el que se adaptó |
| keywords_matched | JSONB | |

### `generated_artifacts`
| Campo | Tipo | Notas |
|-------|------|-------|
| artifact_type | String | resume / apply_checklist / outreach / cover_letter |
| content_md | Text | |
| pipeline_item_id | FK | Nullable |
| artifact_metadata | JSONB | |

### `company_research_briefs`
| Campo | Tipo | Notas |
|-------|------|-------|
| company_name | String | |
| brief | JSONB | overview, culture, hiring_signals, ... |
| company_memory_id | FK | Nullable |

## Enums importantes

Definidos en `backend/app/utils/enums.py`:

- `SearchStatus`: pending, partial, complete, failed
- `RemoteType`, `RemoteScope`, `EligibilityFlag`
- `ApplicationEventType`: saved, applied, recruiter_contacted, ...
- `ArtifactType`: resume, apply_checklist, outreach, cover_letter
- `TriageRecommendation`: evaluate, maybe, skip
- `ConnectorId`: greenhouse, lever, ashby, remotive, arbeitnow, jobspy, usajobs

## Notas para migraciones futuras

- Hoy: `scripts/init_db.py` usa `Base.metadata.create_all()`.
- Existe `alembic/versions/001_initial.py` pero **no está en el flujo activo**.
- Para añadir columnas: editar modelos + `make init-db` (create_all no altera columnas existentes — requiere ALTER manual o Alembic si se activa).
- Gap P2-15: falta UNIQUE constraint `(ats, slug)` en DB (solo validación en app).
