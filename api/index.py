from __future__ import annotations

import hashlib
import math
import re
from collections import Counter

from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from pypdf import PdfReader

app = FastAPI(title="DocuQA API", version="1.0.0")
chunks: list[dict] = []
FALLBACK = "I could not find this in the document"


class QueryRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=20)


def embedding(text: str) -> Counter:
    return Counter(re.findall(r"[\w-]+", text.lower()))


def score(query: str, text: str) -> float:
    q, t = embedding(query), embedding(text)
    shared = sum(value for token, value in q.items() if token in t)
    return shared / max(sum(q.values()), 1)


def split(text: str, size: int = 900) -> list[str]:
    words = text.split()
    return [" ".join(words[i : i + size // 5]) for i in range(0, len(words), max(size // 5, 1))]


@app.get("/")
def root() -> dict[str, str]:
    return {"service": "docuqa", "message": "Use /docs for the API or the Streamlit frontend."}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "docuqa", "vector_store": "vercel-ephemeral"}


@app.get("/manus-routes.json")
def routes() -> dict:
    return {"routes": [{"path": "/", "title": "DocuQA API"}, {"path": "/docs", "title": "API documentation"}]}


@app.get("/documents")
def documents() -> dict:
    grouped: dict[str, set[int]] = {}
    for item in chunks:
        grouped.setdefault(item["document"], set()).add(item["page"])
    return {"documents": [{"document": name, "chunks": sum(x["document"] == name for x in chunks), "pages": len(pages)} for name, pages in grouped.items()], "total_chunks": len(chunks)}


@app.post("/documents")
async def upload_documents(files: list[UploadFile] = File(...)) -> dict:
    added, pages_read, names = 0, 0, []
    for file in files:
        filename = file.filename or "upload.pdf"
        if not filename.lower().endswith(".pdf"):
            raise HTTPException(400, "Only PDF files are supported")
        content = await file.read()
        if len(content) > 20 * 1024 * 1024:
            raise HTTPException(400, "PDF exceeds the 20 MB file-size limit")
        try:
            reader = PdfReader(content)
        except Exception as exc:
            raise HTTPException(400, "The uploaded file is not a readable PDF") from exc
        file_chunks = 0
        for page_number, page in enumerate(reader.pages, start=1):
            text = re.sub(r"\s+", " ", page.extract_text() or "").strip()
            if not text:
                continue
            pages_read += 1
            for part in split(text):
                chunk_id = hashlib.sha1(f"{filename}:{page_number}:{part}".encode()).hexdigest()[:12]
                chunks.append({"chunk_id": chunk_id, "text": part, "document": filename, "page": page_number})
                file_chunks += 1
        if file_chunks == 0:
            raise HTTPException(400, "No extractable text was found in the PDF")
        names.append(filename)
        added += file_chunks
    return {"status": "indexed", "documents": names, "chunks_added": added, "pages_read": pages_read}


@app.post("/query")
def query(request: QueryRequest) -> dict:
    ranked = sorted(({**item, "score": score(request.question, item["text"])} for item in chunks), key=lambda x: x["score"], reverse=True)[: request.top_k]
    supported = [item for item in ranked if item["score"] > 0]
    if not supported:
        return {"question": request.question, "answer": FALLBACK, "citations": [], "retrieved_chunks": ranked, "provider": "vercel-extractive"}
    best = supported[0]
    answer = best["text"].split(". ")[0].strip()
    return {"question": request.question, "answer": answer, "citations": [{"document": item["document"], "page": item["page"], "chunk_id": item["chunk_id"]} for item in supported[:3]], "retrieved_chunks": ranked, "provider": "vercel-extractive"}
