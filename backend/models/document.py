# backend/models/document.py
# SQLAlchemy model representing an ingested document in the RAG system.

from .database import db
from datetime import datetime


class Document(db.Model):
    """
    Represents a document that has been ingested into the RAG pipeline.
    Tracks metadata alongside the vector store entry.
    """

    __tablename__ = "documents"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    content = db.Column(db.Text, nullable=False)
    source = db.Column(db.String(255), nullable=True)          # URL, filename, or label
    chunk_count = db.Column(db.Integer, default=0)             # How many chunks were created
    is_indexed = db.Column(db.Boolean, default=False)          # Whether it's in ChromaDB
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self) -> dict:
        """Serialize model to a JSON-safe dict."""
        return {
            "id": self.id,
            "title": self.title,
            "content": self.content,
            "source": self.source,
            "chunk_count": self.chunk_count,
            "is_indexed": self.is_indexed,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }

    def __repr__(self):
        return f"<Document id={self.id} title='{self.title}' indexed={self.is_indexed}>"
