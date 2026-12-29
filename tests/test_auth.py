import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from backend.api import app
from backend.database import Base, get_db
from backend.auth import create_user, RegisterRequest


@pytest.fixture
def client(monkeypatch):

    monkeypatch.setenv(
        "OPSPILOT_JWT_SECRET",
        "test-only-secret-key-" * 4
    )

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    Base.metadata.create_all(engine)

    with Session(engine) as db:

        for role in ["admin", "viewer"]:

            create_user(
                db,
                RegisterRequest(
                    username=role,
                    password="test-password-12345",
                    role=role
                )
            )

    def override_db():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_db] = override_db

    test_client = TestClient(app)

    try:
        yield test_client

    finally:
        test_client.close()

        app.dependency_overrides.pop(
            get_db,
            None
        )

        engine.dispose()


def login_headers(client, username):

    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": username,
            "password": "test-password-12345"
        }
    )

    assert response.status_code == 200

    token = response.json()["access_token"]

    return {
        "Authorization": f"Bearer {token}"
    }


def test_protected_endpoint(client):

    response = client.get("/api/v1/diagnostics")

    assert response.status_code == 401


def test_valid_login(client):

    headers = login_headers(client, "admin")

    response = client.get(
        "/api/v1/auth/me",
        headers=headers
    )

    assert response.status_code == 200

    assert response.json()["role"] == "admin"


def test_invalid_login(client):

    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "admin",
            "password": "wrong-password"
        }
    )

    assert response.status_code == 401


def test_invalid_token(client):

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid-token"}
    )

    assert response.status_code == 401


def test_viewer_cannot_register(client):

    headers = login_headers(client, "viewer")

    response = client.post(
        "/api/v1/auth/register",
        headers=headers,
        json={
            "username": "new-user",
            "password": "test-password-12345",
            "role": "operator"
        }
    )

    assert response.status_code == 403


def test_viewer_cannot_create_history(client):

    headers = login_headers(client, "viewer")

    response = client.post(
        "/api/v1/history",
        headers=headers
    )

    assert response.status_code == 403


def test_admin_can_register(client):

    headers = login_headers(client, "admin")

    response = client.post(
        "/api/v1/auth/register",
        headers=headers,
        json={
            "username": "new-operator",
            "password": "test-password-12345",
            "role": "operator"
        }
    )

    assert response.status_code == 201
    assert response.json()["role"] == "operator"