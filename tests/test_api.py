import pytest
from fastapi.testclient import TestClient

from backend.api import app
from backend.auth import get_current_user

client = TestClient(app)
@pytest.fixture(autouse=True)
def authenticated_api_tests():

    app.dependency_overrides[
        get_current_user
    ] = lambda: None

    yield

    app.dependency_overrides.pop(
        get_current_user,
        None
    )


def test_root():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["application"] == "OpsPilot AI"


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_system():
    response = client.get("/api/v1/system")

    assert response.status_code == 200
    assert "operating_system" in response.json()


def test_cpu():
    response = client.get("/api/v1/cpu")

    assert response.status_code == 200
    assert "cpu_usage_percent" in response.json()


def test_memory():
    response = client.get("/api/v1/memory")

    assert response.status_code == 200
    assert "ram_usage_percent" in response.json()


def test_disk():
    response = client.get("/api/v1/disk")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_diagnostics():
    response = client.get("/api/v1/diagnostics")

    assert response.status_code == 200
    assert "health_analysis" in response.json()


def test_invalid_endpoint():
    response = client.get("/invalid")

    assert response.status_code == 404

def test_legacy_dashboard_redirect():
    response = client.get("/dashboard", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "/ui/"


def test_dashboard_built_or_explains_missing_build():
    from backend.api import react_dist
    response = client.get("/ui/")
    if react_dist.is_dir():
        assert response.status_code == 200
        assert "OpsPilot AI" in response.text
    else:
        assert response.status_code == 503
        assert "npm run build" in response.json()["detail"]
