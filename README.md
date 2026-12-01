# DocuQA // Archive Signal

DocuQA is an original PDF question-answering RAG application built around FastAPI and Streamlit. It follows the useful architecture described in the referenced tutorial while adding page citations, strict evidence-only answers, file validation, health monitoring, a retrieval inspector, tests, and a 15-question evaluation set. See `REFERENCE_NOTES.md` for the comparison.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn backend.main:app --reload --port 3000
# in a second terminal
streamlit run frontend/streamlit_app.py --server.port 8501
```

Open `http://localhost:8501`. The API docs are at `http://localhost:3000/docs` and readiness is at `http://localhost:3000/health`.

Without `OPENAI_API_KEY`, the application uses a deterministic local embedding fallback and an extractive answer fallback. With a key, it uses `langchain-openai` for chat answers while still applying the same retrieved-context-only prompt. ChromaDB is used when installed; the storage class retains a minimal local fallback for tests and constrained environments.

## API

`POST /documents` accepts multipart `files` containing PDFs. `GET /documents` returns indexed document summaries. `POST /query` accepts `{ "question": "...", "top_k": 5 }` and returns the answer, citations, provider name, and every retrieved chunk used for inspection. `GET /health` returns service and vector-store status.

## Tests and evaluation

```bash
pytest -q
```

The evaluation prompts and expected answer behavior are in `evaluation/questions.jsonl`. Replace the placeholders in the answerable cases with questions from a target PDF before running a manual quality review.

## Vercel

The repository includes `vercel.json` and `api/index.py` for the stateless FastAPI surface. The Vercel adapter keeps the same health, upload, document, query, citation, and missing-evidence contract, but uses an ephemeral in-memory index and extractive fallback because serverless instances do not provide durable Chroma storage or a long-running Streamlit process. The full Chroma-backed implementation remains in `backend/` and `app/` for local or persistent hosting. Configure `DOCUQA_DATA_DIR` to a durable external store when deploying that full stack outside Vercel.
