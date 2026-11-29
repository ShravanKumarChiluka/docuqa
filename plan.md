# DocuQA implementation plan

## Product
DocuQA is a local-first PDF question-answering workspace. Users upload one or more PDFs, build a searchable index, ask grounded questions, inspect the retrieved evidence, and see document/page citations. The app is intentionally explicit about uncertainty: if retrieved evidence does not support an answer, it returns “I could not find this in the document”.

## Technical approach
- **FastAPI backend** (`backend/`): health/readiness endpoint, upload/index endpoint, query endpoint, and request/response models.
- **RAG core** (`app/`): PyPDF extraction with page metadata, deterministic recursive chunking, ChromaDB persistence, embedding-provider abstraction, grounded LLM answer generation, and retrieval inspection.
- **Streamlit frontend** (`frontend/streamlit_app.py`): document upload, indexed-document summary, question form, answer/citations panel, and expandable retrieved-chunks inspector.
- **Provider configuration**: OpenAI-compatible embeddings/chat when `OPENAI_API_KEY` is present, otherwise a deterministic local hashing embedding plus extractive fallback answerer so the app remains runnable without credentials. Provider selection is visible in the UI and documented in `.env.example`.
- **Quality gates**: unit tests for chunking and retrieval, a 15-question evaluation JSONL file with expected answers, and a CLI evaluator for manual/provider-backed checks.

## Project structure
- `app/config.py`: environment-driven settings and upload limits.
- `app/models.py`: shared typed data contracts.
- `app/pdf_processing.py`: PDF validation, extraction, and chunking.
- `app/vector_store.py`: Chroma collection lifecycle, embeddings, retrieval, and citations.
- `app/answering.py`: grounded prompt construction and provider/fallback answer generation.
- `backend/main.py`: FastAPI application and API routes.
- `frontend/streamlit_app.py`: Streamlit client for the API.
- `tests/`: focused unit tests for chunking and retrieval.
- `evaluation/questions.jsonl`: 15 expected-answer prompts for quality review.

## Design direction: Archive Signal

### Design movement
A dark archival workspace with forensic document-inspection cues and electric citation accents.

### Core principles
1. **Evidence is visible**: source pages and retrieved text are first-class UI content.
2. **Dark, calm, precise**: a near-black canvas, measured spacing, and high-contrast panels reduce visual noise.
3. **Operator controls**: indexing status, chunk counts, and retrieval depth are legible without feeling like a dashboard template.
4. **Trust over flourish**: animations are subtle; no decorative imagery competes with source material.

### Color philosophy
Ink-black surfaces (#101820) create an archive-room atmosphere. Teal (#00A6A6) marks live system state and verified evidence. Warm amber (#F2B84B) is reserved for citations and attention states; muted slate text keeps long excerpts readable.

### Layout paradigm
A left evidence rail holds the product identity, system status, and indexed-document count. The main workspace is a vertical reading flow: upload/index first, ask second, then answer and evidence. Retrieved chunks use a staggered forensic-card rhythm rather than a uniform centered grid.

### Signature elements
- `DOCUQA // ARCHIVE SIGNAL` compact wordmark with a teal signal bar.
- Citation chips that pair document names with page numbers.
- Monospace “retrieval trace” labels above evidence excerpts.

### Interaction philosophy
Every primary action gives a compact state response: indexing progress, retrieval count, or fallback reason. Evidence cards can be expanded without losing the answer. Errors are actionable and mention the relevant limit or missing configuration.

### Animation
Use short 120–180ms opacity/translate transitions for panels and status changes only. Avoid looping motion. The teal signal bar may pulse once during indexing, then become static.

### Typography system
Use Space Grotesk for display and interface labels, with IBM Plex Mono for retrieval traces, filenames, page citations, and technical metadata. Body copy stays at 14–16px with 1.55 line height.

### Brand essence
**Positioning:** A transparent PDF research companion for people who need answers they can trace. **Personality:** forensic, calm, honest.

### Brand voice
Headlines are direct and specific; CTAs are verbs. Examples: “Ask the archive.” and “Show me the evidence.”

### Wordmark & logo
A compact `DOCUQA //` wordmark followed by a three-line signal glyph; the glyph becomes a vertical teal rule on narrow layouts.

### Signature brand color
Signal Teal `#00A6A6`.

## Serving
The primary declared runtime serves FastAPI on port 3000 and exposes `/health`, `/docs`, and a minimal landing page. Streamlit runs on port 8501 for the full interactive UI. Both commands are documented and can be launched together locally; the managed runtime keeps FastAPI available for preview health checks.
