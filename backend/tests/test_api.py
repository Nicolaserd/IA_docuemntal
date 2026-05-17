"""Tests del API FastAPI con TestClient."""
from __future__ import annotations

from fastapi.testclient import TestClient


def _client():
    from backend.api import app
    return TestClient(app)


def test_health(isolated_settings):
    r = _client().get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_chat_before_training_fails(isolated_settings):
    client = _client()
    r = client.post(
        "/chat",
        json={"messages": [{"role": "user", "text": "rendicion de cuentas"}], "top_k": 3},
    )
    assert r.status_code == 400


def test_full_api_flow(isolated_settings):
    client = _client()

    r = client.post("/admin/ingest")
    assert r.status_code == 200, r.text
    assert r.json()["num_chunks"] > 0

    r = client.post("/admin/train", json={"epochs": 2, "batch_size": 4})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["epochs"] == 2
    assert "history" in body

    r = client.get("/admin/stats")
    assert r.status_code == 200
    stats = r.json()
    assert stats["ingested"] is True
    assert stats["trained"] is True
    assert stats["num_chunks"] > 0

    r = client.post(
        "/chat",
        json={
            "messages": [
                {"role": "user", "text": "estimacion de ingresos"},
            ],
            "top_k": 3,
        },
    )
    assert r.status_code == 200, r.text
    payload = r.json()
    assert "reply" in payload
    assert len(payload["hits"]) <= 3
    assert "in_domain" in payload


def test_chat_with_history(isolated_settings):
    client = _client()
    client.post("/admin/ingest")
    client.post("/admin/train", json={"epochs": 2, "batch_size": 4})
    r = client.post(
        "/chat",
        json={
            "messages": [
                {"role": "user", "text": "rendicion de cuentas"},
                {"role": "assistant", "text": "EPIP09 es lo más relevante..."},
                {"role": "user", "text": "y que documentos necesito?"},
            ],
            "top_k": 3,
        },
    )
    assert r.status_code == 200, r.text
    assert len(r.json()["hits"]) > 0
