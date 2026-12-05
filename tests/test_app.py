from fastapi.testclient import TestClient

from writecoach.app import app, get_client


def test_index_and_health():
    c = TestClient(app)
    page = c.get("/").text
    assert "Grok Write Coach" in page and "persuasive" in page
    assert c.get("/api/health").json() == {"status": "ok"}


def test_review_endpoint(client_factory):
    fake = client_factory({"corrected": "Hello, how are you?", "changes": [
        {"original": "Hello how", "replacement": "Hello, how", "type": "punctuation", "explanation": "Add a comma after the greeting."}]})
    app.dependency_overrides[get_client] = lambda: fake
    try:
        r = TestClient(app).post("/api/review", json={"text": "Hello how are you?", "tone": "casual"})
        assert r.status_code == 200
        assert r.json()["changes"][0]["start"] == 0
        assert TestClient(app).post("/api/review", json={"text": "", "tone": "casual"}).status_code == 422
    finally:
        app.dependency_overrides.clear()
