# Backend QnA RAG Module

This module supplies the retriever, ingestion, and reranking logic, but it now executes inside the unified `main.py` FastAPI application at the repository root.

## What it does

- Ingests documents (PDF/TXT) with department/role/user access controls.
- Rewrites queries using recent chat history, then performs Pinecone retrieval + cross-encoder reranking.
- Provides both synchronous answers (`POST /ask`) and streaming tokens over `WebSocket /ws/ask_question_with_streaming`.
- Offers optional RAGAS evaluation utilities under `rag_eval/` for offline quality checks.

## Quick start

### Prerequisites

- Python 3.8+
- MongoDB (Atlas or local)
- Pinecone API key + index
- OpenAI or Google API key
- Hugging Face token (for embeddings)
- Redis (chat history)


### Setup (run from repo root)

```bash
git clone <repo-url>
cd erp-bot
python3 -m venv .venv
source .venv/bin/activate        # Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env             # or create .env manually
```

Populate `.env` as described in the main README (MongoDB, Pinecone, OpenAI/Google, Redis, Resend, SMTP, handler emails, etc.).

## Running

Start the unified app:

```bash
python main.py
```

The server listens on `http://127.0.0.1:8502` (Swagger at `/docs`, ReDoc at `/redoc`).

## API (handled by `app/routes.py`)

- `GET /api/schema` — Returns department and role schema for access control.
- `POST /api/ingest` — Admin ingestion endpoint (multipart form data with `file`, `departments`, `min_access_level`).
- `POST /ask` — Non-streaming question-answering (`query`, ).
- `WebSocket /ws/ask_question_with_streaming` — Streaming Q&A connection (send JSON with `query`).
- `GET /api/index-stats` — Returns Pinecone index statistics for monitoring.

## Flow

1. Ingest documents with access metadata via `/api/ingest`.
2. `DocumentRetrievalPipeline` rewrites queries, retrieves from Pinecone, reranks, and returns answers.
3. Access control uses departments + role levels (`Department`, `Role` enums).
4. Optional streaming via `/ws/ask_question_with_streaming` and batch evaluation in `rag_eval/

## Structure

```
source/backend_QnA_Rag_module/
├── retriever.py           # DocumentRetrievalPipeline + reranking
├── rewrite_query.py       # Conversation-aware query rewriting
├── vector_db_ingestion.py # Document chunking and Pinecone ingestion
├── run_streamlit.sh       # Convenience script
├── rag_eval/              # RAGAS evaluation toolset
```


