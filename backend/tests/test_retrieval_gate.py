import json
import os
import pytest
from langchain_core.documents import Document

EVAL = os.path.join(os.path.dirname(__file__), "..", "eval")

@pytest.fixture(scope="module")
def loaded_store():
    from rag import vector_store
    rows = json.load(open(os.path.join(EVAL, "fixtures", "chunks.json"), encoding="utf-8"))
    docs = [Document(page_content=r["text"], metadata={"source": r["source"]}) for r in rows]
    vector_store.add_documents(docs)
    yield vector_store
    for name in {r["source"] for r in rows}:      # clean up so other tests see an empty store
        vector_store.delete(where={"source": name})

def test_retrieval_does_not_regress(loaded_store):
    from rag import retrieve
    path = os.path.join(EVAL, "questions.json")
    questions = [q for q in json.load(open(path, encoding="utf-8")) if "must_contain" in q]
    passed = 0
    for q in questions:
        chunks = retrieve(q["question"], None)
        text = " ".join(doc.page_content for doc, _ in chunks)
        if all(phrase in text for phrase in q["must_contain"]):
            passed += 1
    baseline = json.load(open(os.path.join(EVAL, "retrieval_baseline.json")))["passed"]
    assert passed >= baseline, f"retrieval got worse: {passed} passed, baseline is {baseline}"