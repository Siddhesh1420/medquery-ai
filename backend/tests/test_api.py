import sys
import os
import pytest
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from fastapi.testclient import TestClient
from main import app,limiter

client = TestClient(app)

@pytest.fixture(autouse=True)
def no_rate_limit():
    limiter.enabled = False
    yield
    limiter.enabled = True
    
def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}

def test_upload_rejects_non_pdf():
    r = client.post("/upload", files=[("files", ("notes.txt", b"hello", "text/plain"))])
    assert r.status_code == 400

def test_question_too_long_is_rejected():
    r = client.post("/ask", json={"question": "a" * 1001, "chat_history": []})
    assert r.status_code == 422
    
def test_empty_question_is_rejected():
    r = client.post("/ask", json={"question": "", "chat_history": []})
    assert r.status_code == 422

def test_question_with_no_documents_is_refused():
    r = client.post("/ask", json={"question": "What is diabetes?", "chat_history": []})
    assert r.status_code == 200
    data = r.json()
    assert data["answer"] == "I could not find this information in the uploaded documents."
    assert data["sources"] == []
    
def test_ask_is_rate_limited():
    limiter.enabled = True
    limiter.reset()
    body = {"question": "What is diabetes?", "chat_history": []}
    codes = [client.post("/ask", json=body).status_code for _ in range(11)]
    assert codes[:10] == [200] * 10
    assert codes[-1] == 429