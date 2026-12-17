import json
import pytest
from pydantic import ValidationError

from src.schemas import BugAnalysis
from src.vector_store import cosine_similarity, find_similar_bugs


# --- 1. Тесты математики векторного поиска ---

def test_cosine_similarity_identical_vectors():
    assert cosine_similarity([1.0, 2.0, 3.0], [1.0, 2.0, 3.0]) == pytest.approx(1.0)


def test_cosine_similarity_orthogonal_vectors():
    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)


def test_cosine_similarity_zero_vector_safe():
    assert cosine_similarity([0.0, 0.0], [1.0, 2.0]) == 0.0


# --- 2. Тесты Pydantic-схемы (валидация ответа LLM) ---

def test_bug_analysis_valid_payload():
    payload = {
        "summary": "API returns 500 on PDF export",
        "category": "API/Backend",
        "severity": "High",
        "severity_rationale": "Blocks users from exporting reports.",
        "root_cause_hypothesis": "WeasyPrint MemoryError on large HTML payload.",
        "repro_steps": ["Open Reports", "Click Export PDF"],
        "suggested_owner": "Backend Team",
    }
    model = BugAnalysis.model_validate(payload)
    assert model.category == "API/Backend"
    assert model.severity == "High"
    assert len(model.repro_steps) == 2


def test_bug_analysis_rejects_invalid_severity():
    payload = {
        "summary": "Button color is off",
        "category": "UI",
        "severity": "Blocker",  # недопустимое значение (Literal допускает Critical/High/Medium/Low)
        "severity_rationale": "Cosmetic issue.",
        "root_cause_hypothesis": "Wrong CSS variable.",
        "repro_steps": ["Open Settings"],
        "suggested_owner": "Frontend Team",
    }
    with pytest.raises(ValidationError):
        BugAnalysis.model_validate(payload)


# --- 3. Тест поиска дубликатов (с моком API эмбеддингов) ---

def test_find_similar_bugs_ranks_highest_first(tmp_path, monkeypatch):
    fake_db = tmp_path / "bugs_embeddings.json"
    fake_data = [
        {
            "id": "BUG-1",
            "title": "Token expired 401",
            "category": "API/Backend",
            "severity": "High",
            "embedding": [1.0, 0.0, 0.0],
        },
        {
            "id": "BUG-2",
            "title": "CSS contrast issue",
            "category": "UI",
            "severity": "Low",
            "embedding": [0.0, 1.0, 0.0],
        },
    ]
    fake_db.write_text(json.dumps(fake_data), encoding="utf-8")

    # Подменяем путь к БД и вызов Gemini API локальной заглушкой
    monkeypatch.setattr("src.vector_store.DB_PATH", fake_db)
    monkeypatch.setattr("src.vector_store.get_embedding", lambda text: [0.9, 0.1, 0.0])

    results = find_similar_bugs("User logged out with 401", top_k=2)

    assert len(results) == 2
    assert results[0]["id"] == "BUG-1"
    assert results[0]["similarity"] > results[1]["similarity"]