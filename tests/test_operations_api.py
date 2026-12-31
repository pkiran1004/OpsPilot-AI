from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from backend.api import app
from backend.auth import get_current_user
from backend.operations_api import analyze_log, snapshot_point


def test_pipeline_matches_and_does_not_echo_secret():
    outcome = analyze_log("token=secret-value\nModule not found\nPermission denied\n")
    assert [item["id"] for item in outcome["findings"]] == ["CI-001", "CI-004"]
    assert outcome["findings"][0]["line_numbers"] == [2]
    assert "secret-value" not in str(outcome)


def test_no_failure_match_is_not_success_claim():
    outcome = analyze_log("build started")
    assert outcome["findings"] == []
    assert "No known failure signature" in outcome["summary"]


def test_missing_snapshot_metrics_are_null():
    record = SimpleNamespace(id=1, created_at="2026-01-01", overall_health="UNKNOWN", report={
        "cpu": {"status": "FAILED"}, "memory": {"data": {"ram_usage_percent": 55}},
        "disk": {"data": [{"health_status": "UNKNOWN"}, {"usage_percent": 34}]},
    })
    assert snapshot_point(record) == {
        "id": 1, "timestamp": "2026-01-01", "health": "UNKNOWN",
        "cpu": None, "memory": 55, "disk": 34,
    }


def test_operations_auth_required():
    with TestClient(app) as client:
        assert client.post("/api/v1/operations/pipeline/analyze", json={"log": "failed"}).status_code == 401
        assert client.get("/api/v1/operations/runbooks").status_code == 401


@pytest.fixture
def client():
    app.dependency_overrides[get_current_user] = lambda: None
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.pop(get_current_user, None)


def test_pipeline_api_validation(client):
    assert client.post("/api/v1/operations/pipeline/analyze", json={"log": ""}).status_code == 422
    assert client.post("/api/v1/operations/pipeline/analyze", json={"log": "OOMKilled"}).json()["findings"][0]["id"] == "CI-005"


def test_runbooks_api(client):
    assert any(item["id"] == "CPU-001" for item in client.get("/api/v1/operations/runbooks").json())


def test_oversize_log_is_not_echoed(client):
    secret = "confidential-example-value"
    response = client.post(
        "/api/v1/operations/pipeline/analyze",
        json={"log": secret + "x" * 100_001},
    )
    assert response.status_code == 422
    assert secret not in response.text


def test_integrations_configuration(client, monkeypatch):
    monkeypatch.setenv("OPSPILOT_AWS_MODE", "demo")
    monkeypatch.setenv("OPSPILOT_KUBE_MODE", "disabled")
    monkeypatch.setenv("OPSPILOT_JWT_SECRET", "sensitive-value")
    result = client.get("/api/v1/operations/integrations")
    assert result.status_code == 200
    assert result.json()["aws"] == "demo"
    assert result.json()["kubernetes"] == "disabled"
    assert "sensitive-value" not in result.text


def test_whitespace_pipeline_rejected(client):
    assert client.post("/api/v1/operations/pipeline/analyze", json={"log": " \n\t"}).status_code == 422


@pytest.mark.parametrize("report", [None, [], {"cpu": [], "memory": {"data": 99}, "disk": {"data": [None, "bad", {"usage_percent": 90, "health_status": "UNKNOWN"}]}}])
def test_incomplete_or_legacy_snapshot_report(report):
    record = SimpleNamespace(id=2, created_at="2026-01-01", overall_health="UNKNOWN", report=report)
    point = snapshot_point(record)
    assert point["cpu"] is None and point["memory"] is None and point["disk"] is None


def test_integration_modes_match_collectors(client, monkeypatch):
    monkeypatch.setenv("OPSPILOT_AWS_MODE", " DEMO ")
    monkeypatch.setenv("OPSPILOT_KUBE_MODE", " LOCAL ")
    result = client.get("/api/v1/operations/integrations").json()
    assert result["aws"] == "demo"
    assert result["kubernetes"] == "local"
    assert result["database"] == "sqlite"
