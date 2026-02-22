# backend/routes/health.py
# Health check and system info endpoints.

from flask import Blueprint
from ..utils.response import success
from ..services.rag_service import get_rag_service
import os

health_bp = Blueprint("health", __name__)


@health_bp.route("/health", methods=["GET"])
def health_check():
    """Basic liveness probe — returns 200 if the app is running."""
    return success(data={"status": "healthy"}, message="Service is running")


@health_bp.route("/stats", methods=["GET"])
def stats():
    """Return system stats including vector store info."""
    try:
        rag = get_rag_service()
        rag_stats = rag.get_stats()
    except Exception as e:
        rag_stats = {"error": str(e)}

    return success(data={
        "app": "RAG Full-Stack App",
        "version": "1.0.0",
        "environment": os.getenv("FLASK_ENV", "production"),
        "rag": rag_stats,
    })
