from pydantic import BaseModel, Field


class Citation(BaseModel):
    document: str
    page: int = Field(ge=1)
    chunk_id: str


class RetrievedChunk(BaseModel):
    chunk_id: str
    text: str
    document: str
    page: int = Field(ge=1)
    score: float = Field(ge=0, le=1)


class QueryRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    top_k: int | None = Field(default=None, ge=1, le=20)


class QueryResponse(BaseModel):
    question: str
    answer: str
    citations: list[Citation]
    retrieved_chunks: list[RetrievedChunk]
    provider: str


class UploadResponse(BaseModel):
    status: str
    documents: list[str]
    chunks_added: int
    pages_read: int


class DocumentSummary(BaseModel):
    document: str
    chunks: int
    pages: int


class DocumentsResponse(BaseModel):
    documents: list[DocumentSummary]
    total_chunks: int
