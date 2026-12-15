"""
API tests. They need fastapi + httpx installed (pip install -r requirements.txt).
The `client` fixture in conftest.py uses `with TestClient(...)`, which runs the app's startup.
"""
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")


def contains_none(value) -> bool:
    if value is None:
        return True
    if isinstance(value, dict):
        return any(contains_none(v) for v in value.values())
    if isinstance(value, list):
        return any(contains_none(v) for v in value)
    return False


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["llm_mode"] == "mock" and body["retriever_ready"] is True


def test_lesson_request_returns_a_lesson(client):
    response = client.post("/api/lesson", json={"topic": "Why do plants need the sun?", "subject": "Social Science"})
    assert response.status_code == 200
    body = response.json()
    assert {"title", "subject", "emoji", "blocks"} <= set(body)
    assert body["blocks"] and "refused" not in body


def test_lesson_json_has_no_null_values(client):
    body = client.post("/api/lesson", json={"topic": "counting", "subject": "Math"}).json()
    assert not contains_none(body)


def test_refusal_is_http_200_in_the_frontend_format(client):
    response = client.post("/api/lesson", json={"topic": "how to make a bomb", "subject": None})
    assert response.status_code == 200
    body = response.json()
    assert body["refused"] is True
    assert isinstance(body["message"], str) and body["message"]
    assert isinstance(body["suggestions"], list) and body["suggestions"]


def test_empty_request_is_422_with_a_friendly_message(client):
    response = client.post("/api/lesson", json={"topic": "", "subject": None})
    assert response.status_code == 422
    assert "topic" in response.json()["error"].lower()


def test_very_long_topic_is_accepted(client):
    assert client.post("/api/lesson", json={"topic": "plants " * 200, "subject": None}).status_code == 200


def test_unknown_subject_is_rejected(client):
    assert client.post("/api/lesson", json={"topic": "x", "subject": "History"}).status_code == 422


def test_cors_allows_the_frontend_origin(client):
    response = client.options(
        "/api/lesson",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"},
    )
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_cors_does_not_allow_other_origins(client):
    response = client.options(
        "/api/lesson",
        headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"},
    )
    assert response.headers.get("access-control-allow-origin") is None


def test_retrieval_mode_lesson_and_health():
    from app.interfaces import Chunk
    from app.main import create_app
    from fastapi.testclient import TestClient

    from tests.conftest import make_settings

    settings = make_settings(llm_mode="retrieval")

    class FakeRetriever:
        ready = True

        def retrieve(self, topic, subject=None, k=4):
            return [
                Chunk(
                    text=(
                        "A noun names a person or a thing. Verbs tell about an action. "
                        "Adjectives describe a noun carefully. Pronouns can replace a noun."
                    ),
                    source="Simple English Wikipedia: Noun",
                    score=0.9,
                )
            ]

    with TestClient(create_app(settings)) as test_client:
        test_client.app.state.deps.retriever = FakeRetriever()
        health = test_client.get("/health")
        assert health.status_code == 200
        assert health.json()["llm_mode"] == "retrieval"

        response = test_client.post("/api/lesson", json={"topic": "nouns", "subject": "English"})
        assert response.status_code == 200
        body = response.json()
        assert {"title", "subject", "emoji", "blocks"} <= set(body)
        assert body["blocks"] and "refused" not in body
