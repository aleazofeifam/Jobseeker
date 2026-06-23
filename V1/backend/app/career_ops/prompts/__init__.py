"""Loader for the Career Ops reference prompts.

The markdown references in this folder are ported from the MIT-licensed
career-ops-plugin (see ATTRIBUTION.md at the repo root). They are injected
into LLM system prompts so the skills behave like the original plugin.
"""

from functools import lru_cache
from pathlib import Path

_PROMPTS_DIR = Path(__file__).resolve().parent


@lru_cache
def load_reference(name: str) -> str:
    """Load a reference markdown file by stem (e.g. 'scoring-rubric')."""
    path = _PROMPTS_DIR / f"{name}.md"
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8")
