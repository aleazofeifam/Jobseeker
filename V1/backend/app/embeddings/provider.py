_model = None


def get_embedding_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        from app.config import get_settings

        settings = get_settings()
        _model = SentenceTransformer(settings.embedding_model)
    return _model


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    model = get_embedding_model()
    vectors = model.encode(texts, normalize_embeddings=True)
    return [v.tolist() for v in vectors]


def job_embedding_text(job) -> str:  # noqa: ANN001
    return " ".join(
        filter(
            None,
            [job.title, job.company, job.location_raw or job.city, (job.description_clean or "")[:500]],
        )
    )
