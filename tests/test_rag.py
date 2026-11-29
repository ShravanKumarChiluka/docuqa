from pathlib import Path

from app.config import Settings
from app.pdf_processing import chunk_pages
from app.vector_store import VectorStore


def test_chunking_preserves_page_and_document_metadata():
    settings = Settings(chunk_size=25, chunk_overlap=5)
    chunks = chunk_pages("guide.pdf", [(2, "alpha beta gamma delta epsilon zeta")], settings)
    assert chunks
    assert all(chunk.document == "guide.pdf" for chunk in chunks)
    assert all(chunk.page == 2 for chunk in chunks)
    assert all(chunk.chunk_id for chunk in chunks)


def test_retrieval_returns_semantically_matching_chunk(tmp_path: Path):
    store = VectorStore(tmp_path / "chroma")
    settings = Settings(chunk_size=100)
    chunks = chunk_pages("guide.pdf", [(1, "The launch date is 14 March 2026."), (2, "The color palette is teal and amber.")], settings)
    store.add(chunks)
    results = store.query("When is the launch date?", top_k=1)
    assert len(results) == 1
    assert results[0].page == 1
