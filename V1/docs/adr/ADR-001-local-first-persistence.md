# ADR-001: Persistencia local-first

## Estado
Aceptado

## Contexto
El usuario busca empleo de forma personal. No hay requisito multi-tenant ni cloud en el MVP.

## Decisión
Todos los datos (Postgres, Redis) se almacenan en bind mounts locales `./data/` del repo, no en volúmenes Docker anónimos ni servicios cloud.

## Consecuencias
- **Positivo:** Privacidad, portabilidad (copiar `./data/`), cero coste cloud.
- **Positivo:** Backup simple con `pg_dump` → `./backups/`.
- **Negativo:** Sin sync entre dispositivos.
- **Negativo:** El usuario es responsable de backups.

## Alternativas rechazadas
- Supabase/Neon cloud — complejidad y privacidad CV.
- SQLite — sin pgvector maduro en el stack elegido.
