# backend/services/document_service.py
# Business logic for Document CRUD operations.
# Coordinates between the SQLite DB and the RAG vector store.

import logging
from typing import List, Optional, Tuple
from ..models.database import db
from ..models.document import Document

logger = logging.getLogger(__name__)


class DocumentService:
    """
    Handles all Document operations:
    - Create: validate, save to DB, trigger RAG ingestion
    - Read: list, get by ID
    - Update: modify content, re-ingest into RAG
    - Delete: remove from DB and vector store
    """

    @staticmethod
    def create(title: str, content: str, source: str = None) -> Tuple[Document, str]:
        """
        Create a new document record and ingest it into the RAG pipeline.

        Returns:
            (document, error_message) — error_message is None on success
        """
        # Input validation
        title = title.strip() if title else ""
        content = content.strip() if content else ""

        if not title:
            return None, "Title is required."
        if len(title) > 255:
            return None, "Title must be 255 characters or fewer."
        if not content:
            return None, "Content is required."
        if len(content) < 20:
            return None, "Content is too short (minimum 20 characters)."

        try:
            doc = Document(title=title, content=content, source=source)
            db.session.add(doc)
            db.session.flush()  # Get the ID before commit

            # Ingest into RAG pipeline
            from .rag_service import get_rag_service
            try:
                rag = get_rag_service()
                chunk_count = rag.ingest_document(
                    doc_id=doc.id,
                    title=doc.title,
                    content=doc.content,
                    source=doc.source,
                )
                doc.chunk_count = chunk_count
                doc.is_indexed = True
            except Exception as rag_err:
                # Don't fail the whole request if RAG fails — document is still saved
                logger.error(f"RAG ingestion failed for doc_id={doc.id}: {rag_err}")
                doc.is_indexed = False

            db.session.commit()
            logger.info(f"Document created: id={doc.id} title='{doc.title}'")
            return doc, None

        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to create document: {e}")
            return None, str(e)

    @staticmethod
    def get_all(page: int = 1, per_page: int = 20) -> Tuple[List[Document], int]:
        """Return paginated list of documents, newest first."""
        pagination = Document.query.order_by(Document.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        return pagination.items, pagination.total

    @staticmethod
    def get_by_id(doc_id: int) -> Optional[Document]:
        """Return a single document by ID, or None."""
        return Document.query.get(doc_id)

    @staticmethod
    def update(doc_id: int, title: str = None, content: str = None, source: str = None) -> Tuple[Optional[Document], str]:
        """
        Update a document's fields and re-ingest into RAG if content changed.
        """
        doc = Document.query.get(doc_id)
        if not doc:
            return None, "Document not found."

        content_changed = False

        if title is not None:
            title = title.strip()
            if not title:
                return None, "Title cannot be empty."
            doc.title = title

        if content is not None:
            content = content.strip()
            if len(content) < 20:
                return None, "Content is too short (minimum 20 characters)."
            doc.content = content
            content_changed = True

        if source is not None:
            doc.source = source.strip()

        try:
            # Re-ingest only if content changed
            if content_changed:
                from .rag_service import get_rag_service
                try:
                    rag = get_rag_service()
                    rag.delete_document(doc.id)  # Remove old chunks
                    chunk_count = rag.ingest_document(
                        doc_id=doc.id,
                        title=doc.title,
                        content=doc.content,
                        source=doc.source,
                    )
                    doc.chunk_count = chunk_count
                    doc.is_indexed = True
                except Exception as rag_err:
                    logger.error(f"RAG re-ingestion failed: {rag_err}")
                    doc.is_indexed = False

            db.session.commit()
            return doc, None
        except Exception as e:
            db.session.rollback()
            return None, str(e)

    @staticmethod
    def delete(doc_id: int) -> Tuple[bool, str]:
        """
        Delete a document from DB and remove its chunks from ChromaDB.
        """
        doc = Document.query.get(doc_id)
        if not doc:
            return False, "Document not found."

        try:
            # Remove from vector store first
            from .rag_service import get_rag_service
            try:
                rag = get_rag_service()
                rag.delete_document(doc.id)
            except Exception as rag_err:
                logger.warning(f"Could not delete RAG chunks for doc_id={doc_id}: {rag_err}")

            db.session.delete(doc)
            db.session.commit()
            logger.info(f"Document deleted: id={doc_id}")
            return True, None
        except Exception as e:
            db.session.rollback()
            return False, str(e)
