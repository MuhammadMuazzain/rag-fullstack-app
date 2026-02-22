# backend/models/query_log.py
# Logs every RAG query for audit trail, debugging, and analytics.

from .database import db
from datetime import datetime


class QueryLog(db.Model):
    """
    Audit log of every question asked through the RAG pipeline.
    Stores the question, retrieved context, answer, and metadata.
    """

    __tablename__ = "query_logs"

    id = db.Column(db.Integer, primary_key=True)
    question = db.Column(db.Text, nullable=False)
    answer = db.Column(db.Text, nullable=True)
    sources = db.Column(db.Text, nullable=True)          # JSON string of source doc titles
    retrieved_chunks = db.Column(db.Integer, default=0)  # How many chunks were retrieved
    model_used = db.Column(db.String(100), nullable=True)
    latency_ms = db.Column(db.Integer, nullable=True)    # Response time in milliseconds
    success = db.Column(db.Boolean, default=True)
    error_message = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self) -> dict:
        """Serialize model to a JSON-safe dict."""
        return {
            "id": self.id,
            "question": self.question,
            "answer": self.answer,
            "sources": self.sources,
            "retrieved_chunks": self.retrieved_chunks,
            "model_used": self.model_used,
            "latency_ms": self.latency_ms,
            "success": self.success,
            "error_message": self.error_message,
            "created_at": self.created_at.isoformat(),
        }

    def __repr__(self):
        return f"<QueryLog id={self.id} success={self.success}>"
