from fastapi.testclient import TestClient

from backend.api import app

import pytest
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