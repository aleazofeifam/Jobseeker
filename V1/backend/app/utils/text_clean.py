import re


def clean_description(text: str | None, max_len: int = 5000) -> str:
    if not text:
        return ""
    cleaned = re.sub(r"<[^>]+>", " ", text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:max_len]


def summarize_description(text: str | None, max_len: int = 300) -> str:
    cleaned = clean_description(text)
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[: max_len - 3].rsplit(" ", 1)[0] + "..."
