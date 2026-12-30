import pytest

from backend.rag_engine import (
    cosine_similarity,
    rank_vectors,
    merge_runbooks,
    apply_hybrid_retrieval
)


def test_cosine_similarity():

    score = cosine_similarity(
        [1, 0],
        [1, 0]
    )

    assert score == pytest.approx(1.0)


def test_vector_ranking():

    entries = [
        {
            "id": "CPU-001",
            "vector": [1, 0]
        },
        {
            "id": "DISK-001",
            "vector": [0, 1]
        }
    ]

    results = rank_vectors(
        [1, 0],
        entries
    )

    assert len(results) == 1

    assert results[0]["id"] == "CPU-001"


def test_merge_without_duplicates():

    keyword_results = [
        {"id": "CPU-001"}
    ]

    semantic_results = [
        {
            "id": "CPU-001",
            "semantic_score": 0.95
        }
    ]

    results = merge_runbooks(
        keyword_results,
        semantic_results
    )

    assert len(results) == 1

    assert results[0]["semantic_score"] == 0.95


@pytest.fixture
def sample_result():

    return {
        "question": "Why is CPU high?",
        "source": "knowledge",
        "answer": "Keyword search result",
        "knowledge": [
            {"id": "CPU-001"}
        ]
    }


def test_rag_disabled(
    monkeypatch,
    sample_result
):

    monkeypatch.setenv(
        "OPSPILOT_RAG_ENABLED",
        "false"
    )

    result = apply_hybrid_retrieval(
        sample_result
    )

    assert result["rag_status"] == "disabled"

    assert result["retrieval_method"] == "keyword"


def test_rag_fallback(
    monkeypatch,
    sample_result
):

    monkeypatch.setenv(
        "OPSPILOT_RAG_ENABLED",
        "true"
    )

    def unavailable(question):

        raise RuntimeError(
            "Embedding model unavailable"
        )

    monkeypatch.setattr(
        "backend.rag_engine.semantic_search",
        unavailable
    )

    result = apply_hybrid_retrieval(
        sample_result
    )

    assert result["rag_status"] == "unavailable"

    assert result["retrieval_method"] == "keyword"

    assert result["knowledge"] == sample_result["knowledge"]


def test_hybrid_retrieval(
    monkeypatch,
    sample_result
):

    monkeypatch.setenv(
        "OPSPILOT_RAG_ENABLED",
        "true"
    )

    monkeypatch.setattr(
        "backend.rag_engine.semantic_search",
        lambda question: [{
            "id": "MEM-001",
            "semantic_score": 0.85
        }]
    )

    result = apply_hybrid_retrieval(
        sample_result
    )

    assert result["rag_status"] == "success"

    assert result["retrieval_method"] == "hybrid"

    assert len(result["knowledge"]) == 2