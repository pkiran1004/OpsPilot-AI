import pytest

from types import SimpleNamespace

from fastapi.testclient import TestClient

from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from backend.api import app
from backend.database import Base, get_db
from backend.auth import get_current_user


@pytest.fixture
def client():

    engine = create_engine(

        "sqlite://",

        connect_args={
            "check_same_thread": False
        },

        poolclass=StaticPool
    )

    Base.metadata.create_all(engine)

    state = {
        "role": "operator"
    }

    def override_db():

        with Session(engine) as db:

            yield db

    def override_user():

        return SimpleNamespace(
            username="test-user",
            role=state["role"]
        )

    app.dependency_overrides[
        get_db
    ] = override_db

    app.dependency_overrides[
        get_current_user
    ] = override_user

    test_client = TestClient(app)

    try:

        yield test_client, state

    finally:

        test_client.close()

        app.dependency_overrides.pop(
            get_db,
            None
        )

        app.dependency_overrides.pop(
            get_current_user,
            None
        )

        engine.dispose()


def create_sample_incident(client):

    response = client.post(

        "/api/v1/incidents/",

        json={
            "title": "Test application failure",

            "description":
                "Simulated Kubernetes application failure",

            "severity": "HIGH"
        }
    )

    assert response.status_code == 201

    return response.json()


def test_create_incident(client):

    api, state = client

    incident = create_sample_incident(api)

    assert incident["status"] == "OPEN"

    response = api.get(
        f'/api/v1/incidents/{incident["id"]}/timeline'
    )

    assert response.status_code == 200

    assert response.json()[0]["action"] == "CREATED"


def test_viewer_permissions(client):

    api, state = client

    state["role"] = "viewer"

    response = api.get(
        "/api/v1/incidents/"
    )

    assert response.status_code == 200

    response = api.post(

        "/api/v1/incidents/",

        json={
            "title": "Test incident",

            "description": "This is a test incident",

            "severity": "HIGH"
        }
    )

    assert response.status_code == 403


def test_invalid_transition(client):

    api, state = client

    incident = create_sample_incident(api)

    response = api.patch(

        f'/api/v1/incidents/{incident["id"]}/status',

        json={
            "status": "CLOSED",
            "note": "Invalid direct closure"
        }
    )

    assert response.status_code == 409


def test_incident_lifecycle(client):

    api, state = client

    incident = create_sample_incident(api)

    incident_id = incident["id"]

    path = (
        f"/api/v1/incidents/{incident_id}/status"
    )

    response = api.patch(

        path,

        json={
            "status": "INVESTIGATING",
            "note": "Investigation started"
        }
    )

    assert response.status_code == 200

    response = api.patch(

        path,

        json={
            "status": "RESOLVED",

            "note": "Simulated resolution verified",

            "root_cause": "Test configuration error",

            "resolution_summary":
                "Test configuration corrected"
        }
    )

    assert response.status_code == 200

    response = api.patch(

        path,

        json={
            "status": "CLOSED",

            "note": "Test investigation reviewed"
        }
    )

    assert response.status_code == 200

    response = api.get(
        f"/api/v1/incidents/{incident_id}/rca"
    )

    report = response.json()

    assert report["report_status"] == "CLOSED_RECORD"

    assert report["incident"]["status"] == "CLOSED"

    assert len(report["timeline"]) == 4


def test_diagnostic_incident(
    client,
    monkeypatch
):

    api, state = client

    monkeypatch.setattr(

        "backend.incident_api.ask_assistant",

        lambda question, source: {

            "status": "CRITICAL",

            "timestamp":
                "2026-12-30T10:00:00+00:00",

            "assessment_complete": True,

            "observations": [
                {
                    "resource": "test-pod",

                    "status": "CRITICAL",

                    "reason": "CrashLoopBackOff"
                }
            ]
        }
    )

    response = api.post(

        "/api/v1/incidents/from-diagnostics",

        json={
            "source": "kubernetes"
        }
    )

    assert response.status_code == 201

    assert response.json()["severity"] == "HIGH"


def test_normal_diagnostics(
    client,
    monkeypatch
):

    api, state = client

    monkeypatch.setattr(

        "backend.incident_api.ask_assistant",

        lambda question, source: {
            "status": "NORMAL"
        }
    )

    response = api.post(

        "/api/v1/incidents/from-diagnostics",

        json={
            "source": "system"
        }
    )

    assert response.status_code == 409