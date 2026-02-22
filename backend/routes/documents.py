# backend/routes/documents.py
# REST endpoints for Document CRUD operations.
#
# GET    /api/documents          — list all (paginated)
# POST   /api/documents          — create + ingest into RAG
# GET    /api/documents/<id>     — get one
# PUT    /api/documents/<id>     — update
# DELETE /api/documents/<id>     — delete

from flask import Blueprint, request
from ..services.document_service import DocumentService
from ..utils.response import success, created, error, not_found, server_error

documents_bp = Blueprint("documents", __name__)


@documents_bp.route("", methods=["GET"])
def list_documents():
    """List all documents with pagination."""
    try:
        page = int(request.args.get("page", 1))
        per_page = min(int(request.args.get("per_page", 20)), 100)  # Cap at 100
    except ValueError:
        return error("Invalid pagination parameters.")

    docs, total = DocumentService.get_all(page=page, per_page=per_page)

    return success(data={
        "documents": [d.to_dict() for d in docs],
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": (total + per_page - 1) // per_page,
    })


@documents_bp.route("", methods=["POST"])
def create_document():
    """
    Create a new document and ingest it into the RAG pipeline.

    Body (JSON):
        title   (str, required)
        content (str, required)
        source  (str, optional)
    """
    body = request.get_json(silent=True)
    if not body:
        return error("Request body must be valid JSON.")

    doc, err = DocumentService.create(
        title=body.get("title", ""),
        content=body.get("content", ""),
        source=body.get("source"),
    )

    if err:
        return error(err)

    return created(data=doc.to_dict(), message="Document created and indexed.")


@documents_bp.route("/<int:doc_id>", methods=["GET"])
def get_document(doc_id):
    """Get a single document by ID."""
    doc = DocumentService.get_by_id(doc_id)
    if not doc:
        return not_found(f"Document {doc_id} not found.")
    return success(data=doc.to_dict())


@documents_bp.route("/<int:doc_id>", methods=["PUT"])
def update_document(doc_id):
    """
    Update a document's fields. Re-ingests into RAG if content changes.

    Body (JSON): any combination of title, content, source
    """
    body = request.get_json(silent=True)
    if not body:
        return error("Request body must be valid JSON.")

    doc, err = DocumentService.update(
        doc_id=doc_id,
        title=body.get("title"),
        content=body.get("content"),
        source=body.get("source"),
    )

    if err:
        return not_found(err) if "not found" in err.lower() else error(err)

    return success(data=doc.to_dict(), message="Document updated.")


@documents_bp.route("/<int:doc_id>", methods=["DELETE"])
def delete_document(doc_id):
    """Delete a document and remove its chunks from the vector store."""
    ok, err = DocumentService.delete(doc_id)
    if not ok:
        return not_found(err) if "not found" in err.lower() else server_error(err)
    return success(message=f"Document {doc_id} deleted.")
