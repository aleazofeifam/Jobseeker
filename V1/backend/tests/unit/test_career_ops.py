import pytest

from app.career_ops.skills.evaluate import grade_for_score
from app.llm import openrouter_client


@pytest.mark.parametrize(
    ("score", "grade"),
    [
        (5.0, "A"),
        (4.5, "A"),
        (4.4, "B"),
        (3.5, "B"),
        (3.0, "C"),
        (2.9, "D"),
        (2.0, "D"),
        (1.5, "F"),
        (1.0, "F"),
    ],
)
def test_grade_for_score(score: float, grade: str):
    assert grade_for_score(score)[0] == grade


def test_strip_code_fence_json():
    raw = """```json\n{\"a\": 1}\n```"""
    assert openrouter_client._strip_code_fence(raw) == '{"a": 1}'


def test_strip_code_fence_plain():
    assert openrouter_client._strip_code_fence("  {\"a\": 1}  ") == '{"a": 1}'


def test_complete_json_parses_fenced(monkeypatch):
    monkeypatch.setattr(openrouter_client, "complete", lambda *a, **k: '```json\n{"score": 3.5}\n```')
    assert openrouter_client.complete_json("sys", "user") == {"score": 3.5}


def test_complete_json_extracts_embedded_object(monkeypatch):
    monkeypatch.setattr(
        openrouter_client,
        "complete",
        lambda *a, **k: 'Aquí tienes el resultado: {"score": 4.0, "grade": "B"} listo.',
    )
    assert openrouter_client.complete_json("sys", "user") == {"score": 4.0, "grade": "B"}


def test_complete_json_raises_on_garbage(monkeypatch):
    monkeypatch.setattr(openrouter_client, "complete", lambda *a, **k: "no hay json aquí")
    with pytest.raises(openrouter_client.LLMError):
        openrouter_client.complete_json("sys", "user")


def test_evaluate_uses_client(monkeypatch):
    from app.career_ops.skills import evaluate as evaluate_skill

    monkeypatch.setattr(
        evaluate_skill.openrouter_client,
        "complete_json",
        lambda *a, **k: {"score": 6.0, "archetype": "Technology/Engineering", "summary": "x", "sections": {}},
    )
    result = evaluate_skill.evaluate_job("job text", "profile")
    # Score is clamped to the 1.0-5.0 range and graded.
    assert result["score"] == 5.0
    assert result["grade"] == "A"
    assert result["label"] == "Excellent Match"
