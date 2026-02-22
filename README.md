# RAG Full-Stack Application

A production-ready full-stack AI application featuring a **Retrieval-Augmented Generation (RAG)** pipeline, Flask REST API, SQLite database, and Streamlit frontend.

---

## Architecture

```
┌─────────────────────┐         ┌──────────────────────────────────┐
│   Streamlit UI      │  HTTP   │        Flask REST API            │
│   frontend/app.py   │────────▶│        run.py + backend/         │
└─────────────────────┘         └────────────┬─────────────────────┘
                                             │
                          ┌──────────────────┼──────────────────┐
                          │                  │                  │
                  ┌───────▼──────┐   ┌───────▼──────┐  ┌───────▼──────┐
                  │   SQLite DB  │   │   ChromaDB   │  │  OpenAI API  │
                  │  (SQLAlchemy)│   │ (Vector Store│  │  GPT-4o-mini │
                  └──────────────┘   └──────────────┘  └──────────────┘
```

**Stack:**
- **Backend:** Python + Flask + SQLAlchemy + SQLite
- **AI/RAG:** LangChain + ChromaDB + OpenAI (GPT-4o-mini + text-embedding-3-small)
- **Frontend:** Streamlit → connects to Flask API only

---

## Project Structure

```
rag-fullstack-app/
├── run.py                        # Flask entry point
├── requirements.txt
├── .env.example
├── Dockerfile
├── docker-compose.yml
│
├── backend/
│   ├── __init__.py               # App factory
│   ├── models/
│   │   ├── database.py           # SQLAlchemy instance
│   │   ├── document.py           # Document model
│   │   └── query_log.py          # QueryLog model
│   ├── services/
│   │   ├── rag_service.py        # RAG pipeline (chunking, embedding, retrieval, generation)
│   │   ├── document_service.py   # Document CRUD + RAG coordination
│   │   └── query_service.py      # Query execution + logging
│   ├── routes/
│   │   ├── health.py             # GET /api/health, /api/stats
│   │   ├── documents.py          # CRUD /api/documents
│   │   └── queries.py            # RAG /api/queries
│   └── utils/
│       └── response.py           # Standardized JSON response helpers
│
├── frontend/
│   └── app.py                    # Streamlit UI
│
└── docs/
    └── api.md                    # Full API reference
```

---

## Quick Start

### 1. Clone and set up environment

```bash
git clone https://github.com/yourusername/rag-fullstack-app
cd rag-fullstack-app

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
```

### 3. Start the Flask API

```bash
python run.py
# API running at http://localhost:5000
```

### 4. Start the Streamlit frontend

```bash
# In a new terminal
streamlit run frontend/app.py
# UI running at http://localhost:8501
```

---

## Docker Deployment

```bash
# Build and run
docker-compose up --build

# API: http://localhost:5000
# Then run Streamlit locally: streamlit run frontend/app.py
```

---

## Usage

1. **Add Documents** — Go to "Manage Documents" → paste any text → click "Ingest Document"
2. **Ask Questions** — Go to "Ask a Question" → type your question → get AI-generated answers grounded in your documents
3. **View History** — Go to "Query History" to see all past questions, answers, sources, and latency

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Liveness check |
| GET | `/api/stats` | System stats |
| GET | `/api/documents` | List all documents |
| POST | `/api/documents` | Ingest a document |
| GET | `/api/documents/<id>` | Get document |
| PUT | `/api/documents/<id>` | Update document |
| DELETE | `/api/documents/<id>` | Delete document |
| POST | `/api/queries` | Ask a RAG question |
| GET | `/api/queries` | Query history |
| GET | `/api/queries/<id>` | Get query log |
| DELETE | `/api/queries/<id>` | Delete query log |

See `docs/api.md` for full request/response schemas.

---

## RAG Pipeline

```
Document Text
    │
    ▼ RecursiveCharacterTextSplitter (800 chars, 150 overlap)
Semantic Chunks
    │
    ▼ OpenAI text-embedding-3-small
Embeddings
    │
    ▼ ChromaDB (persisted to ./chroma_db)
Vector Store
    │
    ▼ Similarity Search (top 4 chunks)
Retrieved Context
    │
    ▼ GPT-4o-mini + RAG Prompt
Answer + Sources
```

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `OPENAI_API_KEY` | **required** | Your OpenAI API key |
| `FLASK_ENV` | `production` | `development` enables debug mode |
| `FLASK_PORT` | `5000` | API port |
| `DATABASE_URL` | `sqlite:///rag_app.db` | SQLAlchemy DB URL |
| `CHROMA_PERSIST_DIR` | `./chroma_db` | ChromaDB storage path |
| `LLM_MODEL` | `gpt-4o-mini` | OpenAI chat model |
| `EMBEDDING_MODEL` | `text-embedding-3-small` | OpenAI embedding model |
| `CHUNK_SIZE` | `800` | Characters per chunk |
| `CHUNK_OVERLAP` | `150` | Overlap between chunks |
| `TOP_K_RETRIEVAL` | `4` | Chunks retrieved per query |

---

## Requirements

- Python 3.10+
- OpenAI API key with GPT-4o access
