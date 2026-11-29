from __future__ import annotations

import math
import re
from collections import Counter
from pathlib import Path

from app.models import DocumentSummary, RetrievedChunk
from app.pdf_processing import TextChunk

try:
    import chromadb
except ImportError:  # pragma: no cover - exercised only in minimal environments
    chromadb = None


class HashEmbedding:
    """Small deterministic embedding used for offline development and tests."""

    def __init__(self, dimensions: int = 256):
        self.dimensions = dimensions

    def embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        for token in re.findall(r"[\w-]+", text.lower()):
            vector[hash(token) % self.dimensions] += 1.0
        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / norm for value in vector]


class VectorStore:
    def __init__(self, persist_directory: Path):
        self.embedding = HashEmbedding()
        self._chunks: dict[str, TextChunk] = {}
        self._vectors: dict[str, list[float]] = {}
        self._collection = None
        if chromadb is not None:
            client = chromadb.PersistentClient(path=str(persist_directory))
            self._collection = client.get_or_create_collection("docuqa_chunks")

    @property
    def backend_name(self) -> str:
        return "chroma" if self._collection is not None else "local-fallback"

    def add(self, chunks: list[TextChunk]) -> None:
        if not chunks:
            return
        if self._collection is not None:
            self._collection.upsert(
                ids=[chunk.chunk_id for chunk in chunks],
                documents=[chunk.text for chunk in chunks],
                embeddings=[self.embedding.embed(chunk.text) for chunk in chunks],
                metadatas=[{"document": chunk.document, "page": chunk.page} for chunk in chunks],
            )
        for chunk in chunks:
            self._chunks[chunk.chunk_id] = chunk
            self._vectors[chunk.chunk_id] = self.embedding.embed(chunk.text)

    def query(self, question: str, top_k: int = 5) -> list[RetrievedChunk]:
        if self._collection is not None:
            result = self._collection.query(query_embeddings=[self.embedding.embed(question)], n_results=top_k)
            ids = result.get("ids", [[]])[0]
            docs = result.get("documents", [[]])[0]
            metas = result.get("metadatas", [[]])[0]
            distances = result.get("distances", [[]])[0]
            retrieved: list[RetrievedChunk] = []
            for index, (chunk_id, text, metadata) in enumerate(zip(ids, docs, metas)):
                distance = float(distances[index]) if index < len(distances) else 1.0
                retrieved.append(
                    RetrievedChunk(
                        chunk_id=chunk_id,
                        text=text,
                        document=metadata["document"],
                        page=int(metadata["page"]),
                        score=max(0.0, min(1.0, 1.0 - distance)),
                    )
                )
            return retrieved
        query_vector = self.embedding.embed(question)
        scored = []
        for chunk_id, vector in self._vectors.items():
            score = sum(a * b for a, b in zip(query_vector, vector))
            chunk = self._chunks[chunk_id]
            scored.append(RetrievedChunk(chunk_id=chunk_id, text=chunk.text, document=chunk.document, page=chunk.page, score=max(0.0, min(1.0, score))))
        return sorted(scored, key=lambda item: item.score, reverse=True)[:top_k]

    def summaries(self) -> list[DocumentSummary]:
        grouped: dict[str, set[tuple[int, str]]] = {}
        for chunk in self._chunks.values():
            grouped.setdefault(chunk.document, set()).add((chunk.page, chunk.chunk_id))
        return [DocumentSummary(document=name, chunks=len(items), pages=len({page for page, _ in items})) for name, items in sorted(grouped.items())]


def keyword_overlap(question: str, text: str) -> float:
    q = Counter(re.findall(r"[\w-]+", question.lower()))
    t = set(re.findall(r"[\w-]+", text.lower()))
    return sum(count for token, count in q.items() if token in t) / max(sum(q.values()), 1)
