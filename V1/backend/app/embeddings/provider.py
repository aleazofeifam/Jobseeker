_model = None


def get_embedding_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        from app.config import get_settings

        settings = get_settings()
        _model = SentenceTransformer(settings.embedding_model)
    return _model


def embed_texts(texts: list[str], *, batch_size: int = 16) -> list[list[float]]:
    if not texts:
        return []
    model = get_embedding_model()
    out: list[list[float]] = []
    for i in range(0, len(texts), batch_size):
        chunk = texts[i : i + batch_size]
        vectors = model.encode(chunk, normalize_embeddings=True)
        out.extend(v.tolist() for v in vectors)
    return out


def job_embedding_text(job) -> str:  # noqa: ANN001
    return " ".join(
        filter(
            None,
            [job.title, job.company, job.location_raw or job.city, (job.description_clean or "")[:500]],
        )
    )
