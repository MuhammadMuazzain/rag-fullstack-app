# backend/routes/queries.py
# REST endpoints for RAG queries and query history.
#
# POST   /api/queries            — ask a question through the RAG pipeline
# GET    /api/queries            — list query history (paginated)
# GET    /api/queries/<id>       — get one query log
# DELETE /api/queries/<id>       — delete a query log

import json
from flask import Blueprint, request
from ..services.query_service import QueryService
from ..utils.response import success, created, error, not_found, server_error

queries_bp = Blueprint("queries", __name__)


@queries_bp.route("", methods=["POST"])
def ask_question():
    """
    Submit a question to the RAG pipeline.

    Body (JSON):
        question (str, required)

    Returns the answer, sources, and full query log record.
    """
    body = request.get_json(silent=True)
    if not body:
        return error("Request body must be valid JSON.")

    log, err = QueryService.ask(question=body.get("question", ""))

    if err and (log is None or not log.success):
        return error(f"Query failed: {err}", status_code=500)

    # Parse sources from JSON string back to list for response
    response_data = log.to_dict()
    try:
        response_data["sources"] = json.loads(log.sources) if log.sources else []
    except Exception:
        response_data["sources"] = []

    return created(data=response_data, message="Query processed.")


@queries_bp.route("", methods=["GET"])
def list_queries():
    """List query history with pagination."""
    try:
        page = int(request.args.get("page", 1))
        per_page = min(int(request.args.get("per_page", 20)), 100)
    except ValueError:
        return error("Invalid pagination parameters.")

    logs, total = QueryService.get_all(page=page, per_page=per_page)

    items = []
    for log in logs:
        d = log.to_dict()
        try:
            d["sources"] = json.loads(log.sources) if log.sources else []
        except Exception:
            d["sources"] = []
        items.append(d)

    return success(data={
        "queries": items,
        "total": total,
        "page": page,
        "per_page": per_page,
    })


@queries_bp.route("/<int:query_id>", methods=["GET"])
def get_query(query_id):
    """Get a single query log by ID."""
    log = QueryService.get_by_id(query_id)
    if not log:
        return not_found(f"Query {query_id} not found.")

    d = log.to_dict()
    try:
        d["sources"] = json.loads(log.sources) if log.sources else []
    except Exception:
        d["sources"] = []

    return success(data=d)


@queries_bp.route("/<int:query_id>", methods=["DELETE"])
def delete_query(query_id):
    """Delete a query log record."""
    ok, err = QueryService.delete(query_id)
    if not ok:
        return not_found(err) if "not found" in err.lower() else server_error(err)
    return success(message=f"Query log {query_id} deleted.")
