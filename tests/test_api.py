import os
import json
import tempfile
import shutil
import pytest
from app.main import create_app


@pytest.fixture(scope="module")
def client():
    # Temp FAISS dir
    faiss_dir = tempfile.mkdtemp()
    os.environ["FAISS_INDEX_DIR"] = faiss_dir
    os.environ["DB_URL"] = "sqlite:///:memory:"
    os.environ["MONGO_URL"] = "mongodb://localhost:27017"
    os.environ["MONGO_DB"] = "support_test"
    os.environ["OPENAI_API_KEY"] = os.environ.get("OPENAI_API_KEY", "test-key")

    app = create_app()
    app.testing = True
    with app.test_client() as c:
        yield c
    shutil.rmtree(faiss_dir, ignore_errors=True)


def test_train_and_message(client, monkeypatch):
    # Mock embeddings and LLM to avoid network
    from app.services import llm as llm_mod

    def fake_embeddings(texts):
        # 3-dim tiny space; normalize later in FAISS layer
        return [[1.0, 0.0, 0.0] for _ in texts]

    def fake_response(prompt: str, model: str | None = None) -> str:
        return "Test answer"

    monkeypatch.setattr(llm_mod, "get_embeddings", fake_embeddings)
    monkeypatch.setattr(llm_mod, "generate_response", fake_response)

    # Train
    r = client.post(
        "/train",
        json={
            "docs": [
                {"id": 1, "text": "Order tracking at example.com/track", "meta": {"source": "faq"}},
                {"id": 2, "text": "Refunds take 5-7 days", "meta": {"source": "policy"}},
            ]
        },
    )
    assert r.status_code == 200, r.data
    assert r.json["added"] == 2

    # Ask
    r2 = client.post(
        "/message",
        json={"channel": "web", "user_id": "u1", "text": "Where is my order?"},
    )
    assert r2.status_code == 200, r2.data
    assert "response" in r2.json
    assert r2.json["decision"] in ("auto", "escalate")
