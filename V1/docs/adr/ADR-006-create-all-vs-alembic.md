# ADR-006: create_all en lugar de Alembic activo

## Estado
Aceptado (MVP)

## Contexto
Existe migración Alembic `001_initial.py` pero el flujo operativo usa `scripts/init_db.py` con `Base.metadata.create_all()`.

## Decisión
- **Runtime:** `make init-db` → create_all (idempotente para tablas nuevas).
- Alembic queda como artefacto futuro, no en CI ni Docker entrypoint.

## Consecuencias
- **Positivo:** Simplicidad para MVP single-developer; añadir tabla = editar modelos + init-db.
- **Negativo:** create_all **no altera** columnas existentes — cambios de schema requieren ALTER manual o activar Alembic.
- **Gap P2-15:** falta UNIQUE constraint en DB; requiere migración real.

## Cuándo revisar
Al añadir auth multi-user o desplegar en producción compartida → activar Alembic como fuente de verdad.
