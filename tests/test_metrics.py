from fastapi.testclient import TestClient

from backend.api import app


def test_metrics_labels_do_not_capture_raw_paths():
    with TestClient(app) as client:
        client.get("/health")
        client.get("/unknown-secret-value")
        result = client.get("/metrics")
    assert result.status_code == 200
    assert "opspilot_http_requests_total" in result.text
    assert 'route="/health"' in result.text
    assert 'route="unmatched"' in result.text
    assert "unknown-secret-value" not in result.text


def test_service_metrics_authenticated(monkeypatch):
    from backend.auth import get_current_user
    with TestClient(app) as client:
        assert client.get("/api/v1/operations/service").status_code == 401
        app.dependency_overrides[get_current_user] = lambda: None
        try:
            client.get("/health")
            data = client.get("/api/v1/operations/service").json()
            assert data["scope"] == "current_api_process"
            assert any(r["route"] == "/health" and r["requests"] >= 1 for r in data["routes"])
        finally:
            app.dependency_overrides.pop(get_current_user, None)


def test_static_asset_names_are_not_telemetry_labels():
    with TestClient(app) as client:
        client.get("/ui/nonexistent-private-filename")
        metrics = client.get("/metrics").text
    assert 'route="/ui/*"' in metrics
    assert "nonexistent-private-filename" not in metrics
