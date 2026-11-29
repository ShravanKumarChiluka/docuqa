from __future__ import annotations

from app.config import Settings
from app.models import RetrievedChunk
from app.vector_store import keyword_overlap

FALLBACK = "I could not find this in the document"


def _context(chunks: list[RetrievedChunk]) -> str:
    return "\n\n".join(f"[{chunk.document}, page {chunk.page}]\n{chunk.text}" for chunk in chunks)


def answer_question(question: str, chunks: list[RetrievedChunk], settings: Settings) -> tuple[str, str]:
    supported = [chunk for chunk in chunks if chunk.score >= 0.10 or keyword_overlap(question, chunk.text) > 0]
    if not supported:
        return FALLBACK, "offline-extractive"
    if settings.openai_api_key:
        try:
            from langchain_openai import ChatOpenAI
            from langchain_core.prompts import ChatPromptTemplate

            prompt = ChatPromptTemplate.from_messages([
                ("system", "Answer only from the supplied PDF context. If the context does not contain the answer, return exactly: I could not find this in the document. Do not use outside knowledge. Keep the answer concise and cite claims inline as [document, page N]."),
                ("human", "Context:\n{context}\n\nQuestion: {question}"),
            ])
            llm = ChatOpenAI(model=settings.openai_chat_model, temperature=0, api_key=settings.openai_api_key, base_url=settings.openai_base_url)
            result = (prompt | llm).invoke({"context": _context(supported), "question": question})
            return str(result.content).strip(), "openai"
        except Exception:
            pass
    best = max(supported, key=lambda chunk: keyword_overlap(question, chunk.text))
    sentences = [sentence.strip() for sentence in best.text.replace("?", ".").split(".") if sentence.strip()]
    answer = ". ".join(sentences[:2]).strip()
    return (answer + ("." if answer and not answer.endswith(".") else "")) or FALLBACK, "offline-extractive"
