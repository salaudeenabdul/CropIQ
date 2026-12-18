from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_chat_ai_failure_reports_unavailable_without_score(monkeypatch):
    def fail_chat(*args, **kwargs):
        raise RuntimeError("Simulated AI unavailability")

    monkeypatch.setattr("app.main.gemini_chat", fail_chat)
    response = client.post(
        "/api/chat",
        json={
            "message": "My cassava leaves are yellow",
            "profile": {"crop": "cassava", "location": "Ilorin"},
            "history": [],
        },
    )

    assert response.status_code == 200
    result = response.json()
    assert result["source"] == "unavailable"
    assert result["health_score"] is None


def test_scan_ai_failure_reports_unavailable(monkeypatch):
    def fail_scan(*args, **kwargs):
        raise RuntimeError("Simulated AI unavailability")

    monkeypatch.setattr("app.main.gemini_scan", fail_scan)
    response = client.post(
        "/api/scan",
        data={"profile": '{"crop":"cassava"}', "language": "en"},
        files={"image": ("leaf.jpg", b"sample image", "image/jpeg")},
    )

    assert response.status_code == 200
    assert response.json()["source"] == "unavailable"
