from backend.ai_engine import (
    search_knowledge,
    ask_assistant,
    get_overall_status,
    get_cluster_observations
)


def test_cpu_knowledge():

    results = search_knowledge(
        "Why is CPU utilization high?"
    )

    assert results[0]["id"] == "CPU-001"


def test_unknown_question():

    results = search_knowledge(
        "Unrecognized example question"
    )

    assert results == []


def test_knowledge_assistant():

    result = ask_assistant(
        "Explain CrashLoopBackOff",
        "knowledge"
    )

    assert result["status"] == "GUIDANCE"
    assert result["knowledge"][0]["id"] == "K8S-001"
    assert result["observations"] == []


def test_critical_status():

    observations = [
        {"status": "NORMAL"},
        {"status": "WARNING"},
        {"status": "CRITICAL"}
    ]

    assert get_overall_status(
        observations
    ) == "CRITICAL"


def test_unavailable_kubernetes(monkeypatch):

    def unavailable():
        raise RuntimeError("Unavailable")

    monkeypatch.setattr(
        "backend.ai_engine.get_kubernetes_report",
        unavailable
    )

    observations = get_cluster_observations()

    assert observations[0]["status"] == "UNKNOWN"