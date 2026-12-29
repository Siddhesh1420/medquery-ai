# MedQuery AI 

[![Tests](https://github.com/Siddhesh1420/medquery-ai/actions/workflows/tests.yml/badge.svg)](https://github.com/Siddhesh1420/medquery-ai/actions/workflows/tests.yml)

A RAG-based (Retrieval-Augmented Generation) medical document assistant that lets you upload PDFs — fact sheets, lab reports, research documents — and ask natural-language questions grounded strictly in the uploaded content. Built to avoid hallucination: every answer is backed by cited sources, or the app honestly says it doesn't know.

##  Features

- **PDF Upload & Chunking** — drag-and-drop or browse to upload multiple PDFs, automatically parsed and embedded into a vector store
- **Document-Grounded Chat** — ask questions and get answers sourced *only* from your uploaded documents, with inline citations
- **Multi-Document Support** — upload several documents and query across all of them, or scope a question to one specific document
- **Fair Cross-Document Retrieval** — when querying across multiple documents, each document gets fair representation in retrieval rather than one document dominating results
- **Source Citation** — every answer shows exactly which document(s) it drew from, extracted directly from the LLM's own reasoning (not just "whatever was retrieved")
- **Hallucination Guardrails** — if information isn't in the uploaded documents, the app says so explicitly instead of guessing
- **Relevance Scoring** — each answer includes a visual relevance/confidence indicator based on vector similarity
- **Document Summarization** — generate a quick bullet-point summary of any uploaded document on demand
- **Conversation Memory** — maintains context across a chat session, including the ability to recall earlier questions
- **Analytics Dashboard** — view upload stats, question history, chunk distribution, and relevance trends over time
- **Duplicate Prevention** — re-uploading a document with the same name cleanly replaces old data instead of duplicating it
- **Safety checks** — relevance gate before the LLM is called, medical disclaimer added in code, upload and input validation, rate limits, CI-tested

## Retrieval pipeline

1. **Vector search** (all-MiniLM-L6-v2) finds chunks that are close in meaning to the question.
2. **BM25 keyword search** finds chunks that contain the question's exact words. This catches definitions that meaning-based search misses, such as the sentence defining "severe" raised blood pressure.
3. **Reciprocal rank fusion** merges the two ranked lists by position instead of score, because vector distances and BM25 scores are on different scales and can't be added.
4. **A cross-encoder reranker** (ms-marco-MiniLM-L-6-v2) reads the question together with each of the top 20 candidates and keeps the best 8. It judges each chunk against the question, which the first two searches cannot do.
5. **A refusal gate:** if even the closest chunk is farther than 1.5 in vector distance, the app says it cannot find the answer instead of guessing.

**Quality gate:** CI loads a saved set of document chunks, runs retrieval on 6 questions with known answer phrases, and fails the build if fewer pass than the stored baseline.

| Retrieval check (3 questions, same set) | Vector search only | Hybrid + reranker |
|---|---|---|
| Questions where the answer chunk was retrieved | 1 of 3 | 3 of 3 |

### Corrective RAG

Retrieval is graded before the model answers, using the reranker's top score on the retrieved chunks, and the answer path depends on the grade:

- **Correct:** answer directly from the retrieved chunks.
- **Ambiguous:** rewrite the question into 1-2 search queries, retrieve again over the same documents and merge the new chunks with the first ones.
- **Incorrect:** rewrite and retrieve again, then use only the new chunks.

A refinement step then splits each chunk into sentences, scores them against the question and keeps the best ones. Table-like chunks, such as lab report tables, are left untouched. The graph is built with LangGraph.

Web search is left out on purpose, so every answer stays grounded in the documents the user uploaded.

**Results on the 50-question evaluation set**
- Refinement cuts the context sent to the model by 52% (321K to 155K characters).
- No question that was answered before is now refused, and out-of-scope questions are still refused 10 of 10.
- A question asking for medicine advice for a blood pressure reading now gets a helpful answer (the reading, and a note that the documents contain no medicine advice) instead of a plain refusal.
- The evaluation caught a bug: refinement split lab-report table cells into tiny fragments and dropped the values, so three lookup questions were refused. A guard and unit tests now cover it.

**Known limitation:** when retrieval is graded "incorrect", the first chunks are discarded, so a question such as "How can I lower my LDL cholesterol?" can be refused when the rewritten queries miss the relevant chunk. Merging the first chunks on this path is the planned fix.

## Evaluation

50 questions across lookup, interpretation, cross-document, short-query, ambiguous-source, no-guidance and out-of-scope cases. A 21-question sample across these types was scored with Ragas (faithfulness and context recall, judged by gpt-oss-20b). The 10 out-of-scope questions were graded by checking that the app refused.

| Question type | n | Faithfulness (before → after) | Context recall (before → after) | False refusals (before → after) |
|---|---|---|---|---|
| Lookup | 9 | 0.85 → 0.83 | 0.89 → 1.00 | 1 → 0 |
| Cross-document | 4 | 0.63 → 0.76 | 0.75 → 1.00 | 1 → 0 |
| Interpretation | 3 | 1.00 → 0.92 | 1.00 → 1.00 | 0 → 0 |
| Short query | 1 | 1.00 → 0.80 | 1.00 → 1.00 | 0 → 0 |
| Ambiguous source | 1 | 1.00 → 1.00 | 0.50 → 0.50 | 0 → 0 |
| No guidance | 3 | 0.84 → 1.00* | 1.00 → 1.00 | 0 → 0 |

"Before" is vector search only. "After" adds hybrid search and a cross-encoder reranker. Refused answers are left out of the faithfulness average, because Ragas scores a correct refusal as 0. Small samples: treat each row as indicative, not precise. Faithfulness moved by a few hundredths in both directions, which is within the noise of the judge.

\* After the upgrade the retrieved chunks changed, and 2 of the 3 no-guidance questions returned a plain "could not find" refusal instead of quoting the report values, so faithfulness is scored on 1 answer. Refusing is safe but less informative; the corrective RAG step (see "Corrective RAG") restores a helpful answer for one of them.

Findings from reading the lowest scores by hand:
- **Two false refusals in the baseline** (`hyp-02`, `x-04`): the right chunk was not retrieved, so the app said it could not find an answer that was in the documents. Hybrid search and reranking now retrieve both chunks (retrieval check 6/6, enforced in CI).
- **One judge error** (`hyp-01`): a correct answer scored 0.0 faithfulness. The free judge model is noisy on small samples, so the retrieval check does not depend on it.
- **Out-of-scope questions: 10 of 10 refused**, before and after. Six were stopped by the distance gate; four passed it and were refused by the model itself, including two that sound like the documents' topics (hypertension in India, diabetes in Africa). The distance gate alone is not enough.

##  Tech Stack

**Frontend**
- React + Vite
- Tailwind CSS
- React Router
- Recharts (data visualization)
- React Markdown
- Axios

**Backend**
- FastAPI (Python)
- LangChain
- ChromaDB (vector store)
- Groq API (LLM inference — `openai/gpt-oss-20b`)
- Sentence embeddings for semantic search

##  Project Structure

```
medquery-ai/
├── backend/
│   ├── main.py           # FastAPI app & routes
│   ├── rag.py             # Retrieval + LLM answer generation
│   ├── embeddings.py       # Embedding model & document parsing
│   ├── schemas.py          # Pydantic request/response models
│   ├── utils.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/     # FileUpload, DocLibrary, ChatMessage, Disclaimer, Navbar
│   │   ├── pages/          # Chat, Dashboard
│   │   ├── api.js          # API client
│   │   └── App.jsx
│   └── package.json
└── README.md
```

##  Getting Started

### Prerequisites
- Python 3.10+
- Node.js 18+
- A [Groq API key](https://console.groq.com)

### Backend Setup

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

pip install -r requirements.txt
```

Create a `.env` file in `backend/` (see `.env.example`):
```
GROQ_API_KEY=your_groq_api_key_here
```

Run the backend:
```bash
uvicorn main:app --reload
```
Backend runs at `http://localhost:8000` — API docs available at `http://localhost:8000/docs`

### Frontend Setup

```bash
cd frontend
npm install
```

Create a `.env` file in `frontend/` (see `.env.example`):
```
VITE_API_URL=http://localhost:8000
```

Run the frontend:
```bash
npm run dev
```
Frontend runs at `http://localhost:5173`

##  Usage

1. Upload one or more PDF documents via the sidebar
2. Ask questions in the chat — optionally scope your question to a specific document using the dropdown
3. View cited sources and a relevance score with each answer
4. Check the Dashboard for usage analytics and question history
5. Click the summarize icon on any document in the library for a quick overview

##  Disclaimer

This tool is built for educational and informational purposes. It is **not** a substitute for professional medical advice, diagnosis, or treatment. Always consult a qualified healthcare provider for medical decisions.

##  Roadmap / Ideas

- [ ] Persistent chat history (currently resets on page refresh)
- [ ] User authentication for multi-user document libraries
- [ ] Support for additional file types (DOCX, images with OCR)
- [ ] Export chat conversations as PDF

##  License

This project is for educational/portfolio purposes.
