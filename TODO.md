# DocuQA TODO

## Upload and index PDF documents
- [x] Let a user upload one or more PDFs.
- [x] Validate file type and file size before processing.
- [x] Extract PDF text with PyPDF and preserve document name and source page metadata.
- [x] Split extracted text into searchable chunks.
- [x] Generate embeddings and store chunks in ChromaDB.
- [x] Show indexed document names and chunk counts in the Streamlit interface.

## Ask grounded questions
- [x] Let a user ask natural-language questions about uploaded documents through Streamlit.
- [x] Retrieve relevant chunks for each question.
- [x] Generate answers using only retrieved document context.
- [x] Return “I could not find this in the document” when evidence is missing.
- [x] Display source-document and source-page citations for grounded answers.

## Retrieval inspector and service operations
- [x] Add a retrieved-chunks inspector showing the evidence used for each answer, including relevance context and metadata.
- [x] Add a `/health` endpoint for service readiness monitoring.
- [x] Expose clear API error messages for invalid files, oversized uploads, empty PDFs, and unavailable providers.

## Quality and learning artifacts
- [x] Add unit tests covering document chunking behavior.
- [x] Add unit tests covering retrieval behavior.
- [x] Include an evaluation file containing 15 questions and expected answers for RAG quality checks.
- [x] Document setup, provider configuration, API routes, Streamlit launch, and the distinction from the reference repository.
