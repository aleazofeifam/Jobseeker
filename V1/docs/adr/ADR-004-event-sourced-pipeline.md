# ADR-004: Pipeline CRM con proyección de eventos

## Estado
Aceptado

## Contexto
El Kanban necesita historial de acciones (applied, notas, follow-ups) sin perder audit trail.

## Decisión
- `application_events` es append-only (fuente de verdad).
- `kanban_stage_id`, `applied_at`, `follow_up_date` se **proyectan** desde eventos via `STAGE_EVENT_MAP`.
- Mover etapa = append evento `stage_changed`, no UPDATE directo de stage.

## Consecuencias
- **Positivo:** Historial completo para stats y debugging.
- **Positivo:** Fácil añadir nuevos tipos de evento.
- **Negativo:** Lectura requiere join o proyección; no event sourcing completo (sin replay engine).

## Implementación
`backend/app/pipeline/crm/events.py`
