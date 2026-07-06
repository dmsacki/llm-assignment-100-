"""
API test script (Task 5).

Run with:  pytest tests/test_api.py -v
(from the project root, with backend/ on PYTHONPATH -- see the pytest.ini
in the project root, or run `PYTHONPATH=backend pytest tests/ -v`)

Uses FastAPI's TestClient (sync) so no separate server process is needed,
and LLM_PROVIDER=mock (the default) so tests run offline / without cost.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_health_ok():
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["knowledge_base_chunks"] > 0


def test_ask_returns_answer_and_sources():
    resp = client.post("/ask", json={"question": "How do I register for courses?", "session_id": "test-1"})
    assert resp.status_code == 200
    body = resp.json()
    assert "answer" in body and len(body["answer"]) > 0
    assert isinstance(body["sources"], list)
    assert body["session_id"] == "test-1"
    assert body["latency_ms"] >= 0


def test_ask_finds_relevant_source_for_hostel_question():
    resp = client.post("/ask", json={"question": "How do I apply for a hostel room?", "session_id": "test-2"})
    assert resp.status_code == 200
    sources = resp.json()["sources"]
    assert any("hostel" in s["title"].lower() for s in sources)


def test_ask_rejects_empty_question():
    resp = client.post("/ask", json={"question": "   ", "session_id": "test-3"})
    assert resp.status_code == 422  # pydantic validation error


def test_ask_missing_question_field():
    resp = client.post("/ask", json={"session_id": "test-4"})
    assert resp.status_code == 422


def test_conversation_memory_persists_within_session():
    session = "test-memory"
    r1 = client.post("/ask", json={"question": "What are the library opening rules?", "session_id": session})
    assert r1.status_code == 200

    history = client.get(f"/sessions/{session}").json()["history"]
    assert len(history) == 1
    assert history[0]["question"] == "What are the library opening rules?"


def test_feedback_endpoint_accepts_valid_rating():
    resp = client.post(
        "/feedback",
        json={"session_id": "test-1", "question": "test?", "answer": "test answer", "rating": "good"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "recorded"


def test_feedback_endpoint_rejects_invalid_rating():
    resp = client.post(
        "/feedback",
        json={"session_id": "test-1", "question": "test?", "answer": "test answer", "rating": "excellent"},
    )
    assert resp.status_code == 400


def test_reingest_endpoint():
    resp = client.post("/admin/reingest")
    assert resp.status_code == 200
    assert resp.json()["chunks"] > 0
