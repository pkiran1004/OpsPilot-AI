import pytest

from backend.kubernetes_monitor import classify_pod


@pytest.mark.parametrize(
    "phase, ready, reason, previous, expected",
    [
        ("Running", True, None, None, "NORMAL"),

        ("Pending", False, None, None, "WARNING"),

        (
            "Running",
            False,
            "CrashLoopBackOff",
            None,
            "CRITICAL"
        ),

        (
            "Pending",
            False,
            "ImagePullBackOff",
            None,
            "CRITICAL"
        ),

        (
            "Failed",
            False,
            "OOMKilled",
            None,
            "CRITICAL"
        ),

        (
            "Running",
            True,
            None,
            "OOMKilled",
            "WARNING"
        )
    ]
)
def test_pod_health(
    phase,
    ready,
    reason,
    previous,
    expected
):

    containers = [{
        "name": "test-container",
        "reason": reason,
        "last_reason": previous
    }]

    result = classify_pod(
        phase,
        ready,
        containers
    )

    assert result["health_status"] == expected

def test_failed_pod_with_previous_oom_still_critical():
    result = classify_pod("Failed", False, [
        {"name": "worker", "last_reason": "OOMKilled", "reason": None}
    ])
    assert result["health_status"] == "CRITICAL"
    assert any(finding["reason"] == "PodFailed" for finding in result["findings"])


@pytest.mark.parametrize("raw", ["not-json", "[]", "null"])
def test_malformed_local_kubeconfig_fails_safely(raw, monkeypatch):
    from fastapi import HTTPException

    from backend.ai_engine import get_cluster_observations
    from backend.kubernetes_api import kubernetes_report

    monkeypatch.setenv("OPSPILOT_KUBE_MODE", "local")
    monkeypatch.setenv("OPSPILOT_KUBE_CONFIG_JSON", raw)
    with pytest.raises(HTTPException) as failure:
        kubernetes_report()
    assert failure.value.status_code == 503
    assert get_cluster_observations()[0]["status"] == "UNKNOWN"


def test_local_kubeconfig_honors_context(monkeypatch):
    from kubernetes.config.config_exception import ConfigException

    from backend.kubernetes_monitor import config, get_kubernetes_report
    monkeypatch.setenv("OPSPILOT_KUBE_MODE", " LOCAL ")
    monkeypatch.setenv("OPSPILOT_KUBE_CONTEXT", "lab-context")
    monkeypatch.setenv("OPSPILOT_KUBE_CONFIG_JSON", "{}")
    def fake_load(data, **kwargs):
        assert data == {}
        assert kwargs["context"] == "lab-context"
        assert kwargs["persist_config"] is False
        raise ConfigException("No cluster contact during test")
    monkeypatch.setattr(config, "load_kube_config_from_dict", fake_load)
    with pytest.raises(ConfigException):
        get_kubernetes_report()
