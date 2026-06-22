# Gap Master: Siguientes Pasos (V3) 🗺️

Este documento sirve como registro de las tareas pendientes y mejoras futuras para la próxima vez que retomes el proyecto. La versión actual (V2) cuenta con ingesta base, búsqueda semántica, persistencia local y Kanban funcional.

## Siguientes Pasos Prioritarios

### 1. Mejoras en la Interfaz (Frontend)
- **Paginación o Scroll Infinito**: Actualmente la búsqueda devuelve los top 20 resultados fijos (`limit=20`). Se debe implementar un sistema de paginación o "Load More" usando un cursor.
- **Detalle de Vacantes en Kanban**: Permitir hacer clic en las tarjetas del Kanban para abrir un modal donde puedas escribir **notas de las entrevistas**, salario esperado y fechas límite.
- **Feedback Visual de Ingesta**: Crear un endpoint `/api/companies/status` para mostrar una barra de progreso en el Frontend cuando se agrega una empresa nueva y está descargando datos.

### 2. Extensión del Motor (Backend)
- **Celery Beat (Automatización)**: Ya está pre-configurado en `celery_app.py`, pero se debe activar el servicio de "Beat" en Docker para que la base de datos se actualice automáticamente (Ej. todos los días a las 2 AM).
- **Nuevos Conectores ATS**: 
  - Desarrollar un conector para **Workday** y **Taleo**, que son comunes en Enterprise (requerirán web scraping más avanzado como Playwright o Selenium).
- **Limpieza Automática (Garbage Collection)**: Tareas de Celery para eliminar vacantes que ya no existan en la página de careers de las empresas (Soft-delete).

### 3. Operaciones y Calidad de Datos
- **Optimización de Embeddings**: Mover la inferencia de HuggingFace a un servidor dedicado si tu máquina local se ralentiza, o utilizar la API de OpenAI/Cohere (con costo) en lugar del modelo local `multilingual-e5-small`.
- **Filtros Avanzados en UI**: Agregar checkboxes en el frontend para forzar filtros exactos de SQL (Ej. "Solo Remote USA") que filtren la base antes de aplicar la distancia de similitud semántica.
