from fastapi.testclient import TestClient

import app.main as main
from app.main import app

client = TestClient(app)


def test_health_ok(monkeypatch):
    """Caminho feliz: Qdrant responde -> 200 e status ok."""
    monkeypatch.setattr(main, "ping", lambda: True)

    resp = client.get("/health")

    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "dependencies": {"qdrant": "ok"}}


def test_health_degraded(monkeypatch):
    """Dependência fora: Qdrant não responde -> 503 e status degraded."""
    monkeypatch.setattr(main, "ping", lambda: False)

    resp = client.get("/health")

    assert resp.status_code == 503
    assert resp.json() == {
        "status": "degraded",
        "dependencies": {"qdrant": "unavailable"},
    }
