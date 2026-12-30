from fastapi.testclient import TestClient

from app.api import routes
from app.main import app
from app.services.storage import LocalStore


def test_health_and_playbook_endpoints():
    client = TestClient(app)
    assert client.get("/health").json() == {"status": "ok"}

    response = client.get("/api/playbook")
    assert response.status_code == 200
    assert len(response.json()["rules"]) == 7


def test_contract_upload_and_list_endpoints(tmp_path, monkeypatch):
    monkeypatch.setattr(routes, "store", LocalStore(tmp_path / "results", tmp_path / "contracts"))
    client = TestClient(app)

    uploaded = client.post(
        "/api/contracts",
        files={"file": ("agreement.txt", b"1. Term. Service starts today.", "text/plain")},
    )
    assert uploaded.status_code == 201
    contract_id = uploaded.json()["id"]

    listed = client.get("/api/contracts")
    assert listed.status_code == 200
    assert any(item["id"] == contract_id for item in listed.json()["items"])


def test_upload_rejects_unsupported_file_type():
    client = TestClient(app)
    response = client.post(
        "/api/contracts",
        files={"file": ("agreement.exe", b"not a contract", "application/octet-stream")},
    )
    assert response.status_code == 415

