from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_healthcheck():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_run_requires_valid_payload():
    response = client.post("/api/campaign-runs", json={})
    assert response.status_code == 422

