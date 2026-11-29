from __future__ import annotations

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse

from app.answering import FALLBACK, answer_question
from app.config import get_settings
from app.models import DocumentsResponse, QueryRequest, QueryResponse, UploadResponse
from app.pdf_processing import DocumentValidationError, chunk_pages, extract_pages
from app.vector_store import VectorStore

settings = get_settings()
store = VectorStore(settings.chroma_dir)
app = FastAPI(title="DocuQA API", version="1.0.0", description="Grounded PDF question answering with source citations.")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.get("/", response_class=HTMLResponse)
def root() -> str:
    return "<h1>DocuQA API</h1><p>Use the Streamlit frontend or visit <a href='/docs'>/docs</a>.</p>"


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "docuqa", "vector_store": store.backend_name}


@app.get("/manus-routes.json")
def route_manifest() -> JSONResponse:
    return JSONResponse({"routes": [{"path": "/", "title": "DocuQA API"}, {"path": "/docs", "title": "API documentation"}]})


@app.get("/documents", response_model=DocumentsResponse)
def documents() -> DocumentsResponse:
    summaries = store.summaries()
    return DocumentsResponse(documents=summaries, total_chunks=sum(item.chunks for item in summaries))


@app.post("/documents", response_model=UploadResponse)
async def upload_documents(files: list[UploadFile] = File(...)) -> UploadResponse:
    added = 0
    pages_read = 0
    names: list[str] = []
    for file in files:
        try:
            content = await file.read()
            pages = extract_pages(file.filename or "upload.pdf", content, settings)
            chunks = chunk_pages(file.filename or "upload.pdf", pages, settings)
            store.add(chunks)
            names.append(file.filename or "upload.pdf")
            added += len(chunks)
            pages_read += len(pages)
        except DocumentValidationError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    return UploadResponse(status="indexed", documents=names, chunks_added=added, pages_read=pages_read)


@app.post("/query", response_model=QueryResponse)
def query(request: QueryRequest) -> QueryResponse:
    chunks = store.query(request.question, request.top_k or settings.top_k)
    answer, provider = answer_question(request.question, chunks, settings)
    citations = [] if answer == FALLBACK else [{"document": chunk.document, "page": chunk.page, "chunk_id": chunk.chunk_id} for chunk in chunks[:3]]
    return QueryResponse(question=request.question, answer=answer, citations=citations, retrieved_chunks=chunks, provider=provider)
