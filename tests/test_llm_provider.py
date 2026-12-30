import pytest
import httpx

from backend.llm_provider import (
    enrich_with_local_llm,
    get_ollama_url
)


@pytest.fixture
def sample_result():

    return {
        "question": "Why is CPU usage high?",
        "source": "knowledge",
        "mode": "offline-rule-based",
        "status": "GUIDANCE",
        "observations": [],
        "knowledge": []
    }


def test_llm_disabled(
    monkeypatch,
    sample_result
):

    monkeypatch.setenv(
        "OPSPILOT_LLM_ENABLED",
        "false"
    )

    result = enrich_with_local_llm(
        sample_result
    )

    assert result["llm_status"] == "disabled"

    assert result["mode"] == "offline-rule-based"


def test_llm_success(
    monkeypatch,
    sample_result
):

    monkeypatch.setenv(
        "OPSPILOT_LLM_ENABLED",
        "true"
    )

    monkeypatch.setattr(
        "backend.llm_provider.generate_explanation",
        lambda result: "Review CPU-intensive processes."
    )

    result = enrich_with_local_llm(
        sample_result
    )

    assert result["llm_status"] == "success"

    assert result["mode"] == "local-llm-enhanced"

    assert result["status"] == "GUIDANCE"


def test_llm_fallback(
    monkeypatch,
    sample_result
):

    monkeypatch.setenv(
        "OPSPILOT_LLM_ENABLED",
        "true"
    )

    def unavailable(result):

        raise httpx.ConnectError(
            "Model unavailable"
        )

    monkeypatch.setattr(
        "backend.llm_provider.generate_explanation",
        unavailable
    )

    result = enrich_with_local_llm(
        sample_result
    )

    assert result["llm_status"] == "unavailable"

    assert result["mode"] == "offline-rule-based"


def test_external_endpoint_rejected(monkeypatch):

    monkeypatch.setenv(
        "OPSPILOT_OLLAMA_URL",
        "https://example.com"
    )

    with pytest.raises(ValueError):

        get_ollama_url()