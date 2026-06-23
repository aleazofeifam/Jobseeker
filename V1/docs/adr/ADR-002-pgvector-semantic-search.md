# ADR-002: Búsqueda semántica con pgvector + BGE-M3 local

## Estado
Aceptado

## Contexto
Se necesita ranking por relevancia semántica además de keywords, sin depender de APIs de embedding de pago.

## Decisión
- Modelo: `BAAI/bge-m3` (1024 dimensiones) vía sentence-transformers.
- Almacenamiento: extensión `pgvector` en PostgreSQL.
- Embeddings calculados en ingestion (crawl) y en búsqueda (query + candidatos).

## Consecuencias
- **Positivo:** Sin coste por token de embedding; datos no salen de la máquina.
- **Negativo:** Primera carga del modelo lenta; Docker CPU puede OOM → cap 75 jobs en búsqueda.
- **Mitigación:** Worker nativo Mac con MPS recomendado para desarrollo.

## Alternativas rechazadas
- OpenAI embeddings — coste y dependencia externa.
- Elasticsearch — infra adicional innecesaria para MVP single-user.
