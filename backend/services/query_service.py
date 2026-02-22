# backend/services/query_service.py
# Handles RAG query execution and query log CRUD.

import json
import time
import logging
from typing import List, Tuple, Optional
from ..models.database import db
from ..models.query_log import QueryLog

logger = logging.getLogger(__name__)


class QueryService:

    @staticmethod
    def ask(question: str) -> Tuple[Optional[QueryLog], str]:
        """
        Execute a RAG query, log it, and return the log record.
        """
        question = question.strip() if question else ""

        if not question:
            return None, "Question cannot be empty."
        if len(question) < 3:
            return None, "Question is too short."
        if len(question) > 2000:
            return None, "Question must be 2000 characters or fewer."

        start_ms = int(time.time() * 1000)
        log = QueryLog(question=question)

        try:
            from .rag_service import get_rag_service
            rag = get_rag_service()
            answer, sources, chunk_count = rag.query(question)

            log.answer = answer
            log.sources = json.dumps(sources)
            log.retrieved_chunks = chunk_count
            log.model_used = "gpt-4o-mini"
            log.latency_ms = int(time.time() * 1000) - start_ms
            log.success = True

        except Exception as e:
            logger.error(f"RAG query failed: {e}")
            log.success = False
            log.error_message = str(e)
            log.latency_ms = int(time.time() * 1000) - start_ms

        db.session.add(log)
        db.session.commit()

        if not log.success:
            return log, log.error_message

        return log, None

    @staticmethod
    def get_all(page: int = 1, per_page: int = 20) -> Tuple[List[QueryLog], int]:
        """Return paginated query history, newest first."""
        pagination = QueryLog.query.order_by(QueryLog.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        return pagination.items, pagination.total

    @staticmethod
    def get_by_id(query_id: int) -> Optional[QueryLog]:
        return QueryLog.query.get(query_id)

    @staticmethod
    def delete(query_id: int) -> Tuple[bool, str]:
        log = QueryLog.query.get(query_id)
        if not log:
            return False, "Query log not found."
        db.session.delete(log)
        db.session.commit()
        return True, None
