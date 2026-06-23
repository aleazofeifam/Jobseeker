# Gap Master: Siguientes Pasos (V3) 🗺️

Este documento sirve como registro de las tareas pendientes y mejoras futuras para la próxima vez que retomes el proyecto. La versión actual (V2) cuenta con ingesta base, búsqueda semántica, persistencia local y Kanban funcional.

## Siguientes Pasos Prioritarios

### 1. Mejoras en la Interfaz (Frontend)
- **Paginación o Scroll Infinito**: Actualmente la búsqueda devuelve los top 20 resultados fijos (`limit=20`). Se debe implementar un sistema de paginación o "Load More" usando un cursor.
- **Detalle de Vacantes en Kanban**: Permitir hacer clic en las tarjetas del Kanban para abrir un modal donde puedas escribir **notas de las entrevistas**, salario esperado y fechas límite.
- [x] Migración de volumen persistente (Postgres a `Bind Mount`).
- [x] Actualizar lógica de búsqueda para soportar Paginación/Limit/Offset en Vector DB.
- [x] Arreglar el bug de hidratación en React causado por `<button>` anidado (`AddCompanyModal.tsx`).
- [x] Corregir los enums de Filtros en UI (Elegibilidad y Modalidad) para coincidir con la Base de Datos.
- [x] Implementar Ingesta Avanzada usando `crawl4ai` y `Scrapling` (bypasseo de Cloudflare) para "Páginas Oficiales de Carreras".
- [x] Actualizar API y UI (`AddCompanyModal.tsx`) para soportar inserción de "Página de Carreras Oficial" y realizar Upserts.

### 2. Siguientes Pasos (Next Session)
1. **Verificación de Ingesta Avanzada**:
   - Monitorear el Celery Worker (`docker logs jobsearch-celery-worker`) para asegurar que `crawl4ai` esté extrayendo limpiamente el Markdown de URLs complejas (ej. ElevenLabs).
2. **Sistema de Recordatorios**:
   - Programar notificaciones o enviar emails si aparecen vacantes "Hot" con alto Score Semántico y Fit Geográfico.
3. **UI / UX**:Nuevos Conectores ATS**: 
  - Desarrollar un conector para **Workday** y **Taleo**, que son comunes en Enterprise (requerirán web scraping más avanzado como Playwright o Selenium).
- **Limpieza Automática (Garbage Collection)**: Tareas de Celery para eliminar vacantes que ya no existan en la página de careers de las empresas (Soft-delete).

### 3. Operaciones y Calidad de Datos
- **Optimización de Embeddings**: Mover la inferencia de HuggingFace a un servidor dedicado si tu máquina local se ralentiza, o utilizar la API de OpenAI/Cohere (con costo) en lugar del modelo local `multilingual-e5-small`.
- **Filtros Avanzados en UI**: Agregar checkboxes en el frontend para forzar filtros exactos de SQL (Ej. "Solo Remote USA") que filtren la base antes de aplicar la distancia de similitud semántica.
