# API Reference

Base URL: `http://localhost:5000/api`

All responses follow this envelope:
```json
{ "success": true, "message": "...", "data": { ... } }
{ "success": false, "error": "..." }
```

---

## Health

### `GET /api/health`
Liveness probe.
```json
{ "success": true, "data": { "status": "healthy" } }
```

### `GET /api/stats`
System statistics including vector store info.
```json
{
  "data": {
    "app": "RAG Full-Stack App",
    "rag": { "total_chunks": 42, "embedding_model": "text-embedding-3-small" }
  }
}
```

---

## Documents

### `GET /api/documents`
List all documents (paginated).

Query params: `page` (default 1), `per_page` (default 20, max 100)

```json
{
  "data": {
    "documents": [ { "id": 1, "title": "...", "chunk_count": 5, "is_indexed": true, ... } ],
    "total": 10, "page": 1, "per_page": 20
  }
}
```

### `POST /api/documents`
Create and ingest a document into the RAG pipeline.

Body:
```json
{
  "title": "Q1 Report",
  "content": "Full document text...",
  "source": "https://example.com"
}
```

Response `201`:
```json
{
  "data": { "id": 1, "title": "Q1 Report", "chunk_count": 6, "is_indexed": true }
}
```

### `GET /api/documents/<id>`
Get a single document.

### `PUT /api/documents/<id>`
Update fields. Re-ingests into RAG if `content` changes.

Body (all optional):
```json
{ "title": "New Title", "content": "Updated text...", "source": "new-source" }
```

### `DELETE /api/documents/<id>`
Delete document from DB and remove its vectors from ChromaDB.

---

## Queries (RAG)

### `POST /api/queries`
Ask a question through the RAG pipeline.

Body:
```json
{ "question": "What were the key findings in Q1?" }
```

Response `201`:
```json
{
  "data": {
    "id": 5,
    "question": "What were the key findings in Q1?",
    "answer": "According to the Q1 Report, the key findings were...",
    "sources": ["Q1 Report"],
    "retrieved_chunks": 4,
    "latency_ms": 1240,
    "model_used": "gpt-4o-mini",
    "success": true
  }
}
```

### `GET /api/queries`
List query history (paginated).

### `GET /api/queries/<id>`
Get a single query log.

### `DELETE /api/queries/<id>`
Delete a query log record.
