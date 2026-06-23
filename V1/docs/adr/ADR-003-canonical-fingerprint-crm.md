# ADR-003: Identidad CRM via canonical_fingerprint

## Estado
Aceptado

## Contexto
El mismo job puede aparecer en Greenhouse, Remotive y el índice local con IDs distintos. El CRM debe trackear "la oportunidad" de forma estable.

## Decisión
- Generar `canonical_fingerprint` = hash(company + title + location) normalizados.
- `ApplicationPipelineItem` enlaza por fingerprint, no por `job_id`.
- Al guardar en pipeline, copiar job a `frozen_snapshot` JSONB.

## Consecuencias
- **Positivo:** Pipeline estable aunque el índice cambie o el job desaparezca del crawl.
- **Positivo:** Dedupe coherente entre fuentes.
- **Negativo:** Colisiones teóricas si normalización es demasiado agresiva.
- **Negativo:** Mismo título en misma empresa distinta ubicación = fingerprints distintos (deseable).

## Implementación
`backend/app/utils/fingerprint.py`, `pipeline/crm/pipeline_service.py`
