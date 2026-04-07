from datetime import datetime

from fastapi.testclient import TestClient

from apps.rec_api.main import app


def test_health() -> None:
    client = TestClient(app)
    res = client.get("/healthz")
    assert res.status_code == 200


def test_feed_schema() -> None:
    client = TestClient(app)
    payload = {
        "user_id": "u1",
        "session_id": "s1",
        "timestamp": datetime.utcnow().isoformat(),
        "k": 5,
        "device_type": "mobile",
    }
    res = client.post("/v1/recommendations/feed", json=payload)
    assert res.status_code == 200
    body = res.json()
    assert "policy_id" in body
    assert "propensity" in body
