# 06 — Glosario de términos

Términos de dominio usados en código, docs y UI. Un LLM debe entender estos conceptos antes de modificar lógica de negocio.

## Identidad y deduplicación

### canonical_fingerprint
Hash estable (SHA-256 truncado) derivado de `company + title + location`. Identifica un job de forma consistente entre fuentes. **Clave del CRM** — el pipeline enlaza por fingerprint, no por job_id.

Archivo: `backend/app/utils/fingerprint.py`

### duplicate_group_id
Agrupa jobs que el deduper considera duplicados aunque tengan fingerprints distintos (ej. variaciones menores de título).

### frozen_snapshot
JSONB inmutable en `ApplicationPipelineItem` con copia del job al momento de guardarlo (title, company, apply_url, salary, etc.). El pipeline **no depende** del job vivo en el índice — si el crawl actualiza o borra el job, el CRM conserva la snapshot.

### source / source_records
Cada job puede tener múltiples `job_source_records` (Greenhouse, Remotive, etc.). `source` en Job es la fuente primaria/canónica.

## Scoring y búsqueda

### final_score
Score de relevancia puro: combinación de similitud semántica, frescura, calidad del listing, match de filtros y peso de fuente. Calculado en `pipeline/scoring/final_score.py`.

### personalized_score
`final_score` + ajustes por `company_memory` (boost empresas favoritas, penalizar avoid, señales sponsorship/remote). Ver `pipeline/personalization/rank_adjustments.py`.

### semantic_score
Similitud coseno entre embedding del query y embedding del job (BGE-M3, 1024d).

### eligibility_flag
Inferido del JD/location: `accessible`, `us_only`, `eu_auth_required`, `unknown`, etc. Ver `pipeline/inference/eligibility.py`.

### remote_type / remote_scope
- **remote_type:** remote, hybrid, onsite, unknown
- **remote_scope:** worldwide, region_eu, us_only, country_specific, unknown

## CRM

### Kanban stage
Etapa visual del pipeline. Slugs: `saved`, `interested`, `applied`, `recruiter-contacted`, `interviewing`, `take-home-assessment`, `offer`, `rejected`, `not-relevant`, `archived`.

### Event sourcing (ligero)
Los `application_events` son append-only. La etapa Kanban y campos como `applied_at` se **proyectan** desde eventos via `STAGE_EVENT_MAP` en `pipeline/crm/events.py`.

### company_memory
Metadata persistente por empresa: aliases, notas usuario, señales sponsorship/remote, status (target/avoid/favorite). Usada para personalización de score.

### target_companies
Registro de empresas con board ATS (Greenhouse/Lever/Ashby). Distinto de `company_memory` — **gap P1:** no están vinculados automáticamente.

### verified (TargetCompany)
Slug validado contra API del ATS. Solo empresas `verified=true AND active=true` entran al crawl masivo.

## Career Ops

### UserProfile (singleton)
Una fila por instalación MVP. CV parseado + prefs (roles, salario, arquetipo).

### archetype
Tipo de rol detectado (ej. Sales/Business Development, Software Engineering). Usado para seleccionar prompts y rúbrica.

### triage / quick_score
Evaluación rápida 0–5 antes de evaluate profundo. Recommendation: `evaluate`, `maybe`, `skip`.

### grade (A–F)
Resultado de evaluate profundo mapeado desde score 1–5 según `scoring-rubric.md`.

### GeneratedArtifact
Output persistido: resume, apply_checklist, outreach, cover_letter.

### async_mode
Flag en POST Career Ops — encola Celery task en lugar de bloquear HTTP.

## Ingestion

### crawl / ingestion run
Proceso que consulta boards ATS y upsert jobs al índice. Auditado en `ingestion_runs`.

### scan (Career Ops)
Wrapper: discover ATS → validate → encolar crawl. No implica LLM.

### CONNECTOR_MOCK_MODE
Si true, conectores devuelven fixtures locales sin red.

## Infra

### create_all
SQLAlchemy crea tablas faltantes. **No altera** columnas existentes. Flujo activo vs Alembic dormido.

### pgvector
Extensión Postgres para almacenar y buscar vectores de embeddings.

### Celery beat
Scheduler que dispara crawl ATS periódico (`CELERY_BEAT_ATS_HOURS`).
