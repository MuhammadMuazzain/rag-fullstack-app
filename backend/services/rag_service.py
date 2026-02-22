# backend/services/rag_service.py
# Core RAG (Retrieval-Augmented Generation) pipeline.
# Handles: document chunking → embedding → ChromaDB storage → retrieval → LLM answer generation.

import os
import logging
import time
from typing import List, Tuple

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain.schema import Document as LCDocument
from langchain.prompts import ChatPromptTemplate

logger = logging.getLogger(__name__)

# ── Constants ─────────────────────────────────────────────────────────────────
CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
EMBEDDING_MODEL    = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
LLM_MODEL          = os.getenv("LLM_MODEL", "gpt-4o-mini")
CHUNK_SIZE         = int(os.getenv("CHUNK_SIZE", "800"))
CHUNK_OVERLAP      = int(os.getenv("CHUNK_OVERLAP", "150"))
TOP_K_RETRIEVAL    = int(os.getenv("TOP_K_RETRIEVAL", "4"))

# ── Prompt Template ───────────────────────────────────────────────────────────
RAG_PROMPT = ChatPromptTemplate.from_template("""
You are a knowledgeable assistant. Answer the user's question using ONLY the context provided below.
If the context does not contain enough information to answer, say so clearly — do not fabricate.

Context:
{context}

Question: {question}

Answer:
""")


class RAGService:
    """
    Encapsulates the full RAG pipeline:
      1. Text splitting (semantic chunking via RecursiveCharacterTextSplitter)
      2. Embedding via OpenAI
      3. Vector storage in ChromaDB (persisted to disk)
      4. Retrieval by semantic similarity
      5. Answer generation via LLM with retrieved context
    """

    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise EnvironmentError("OPENAI_API_KEY is not set.")

        # Embedding model — used for both ingestion and retrieval
        self.embeddings = OpenAIEmbeddings(
            model=EMBEDDING_MODEL,
            openai_api_key=api_key,
        )

        # ChromaDB vector store (persisted to disk)
        self.vectorstore = Chroma(
            collection_name="rag_documents",
            embedding_function=self.embeddings,
            persist_directory=CHROMA_PERSIST_DIR,
        )

        # LLM for answer generation
        self.llm = ChatOpenAI(
            model=LLM_MODEL,
            temperature=0.1,  # Low temp for factual, consistent answers
            openai_api_key=api_key,
        )

        # Text splitter — RecursiveCharacterTextSplitter respects sentence/paragraph boundaries
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
            separators=["\n\n", "\n", ". ", "! ", "? ", " ", ""],
        )

        logger.info(f"RAGService initialized — model={LLM_MODEL}, chroma_dir={CHROMA_PERSIST_DIR}")

    # ── Ingestion ──────────────────────────────────────────────────────────────

    def ingest_document(
        self,
        doc_id: int,
        title: str,
        content: str,
        source: str = None,
    ) -> int:
        """
        Chunk a document and store embeddings in ChromaDB.

        Args:
            doc_id:  SQLite document ID (used as metadata for retrieval tracing)
            title:   Document title
            content: Full text content
            source:  Optional source label

        Returns:
            Number of chunks created and stored
        """
        logger.info(f"Ingesting document id={doc_id} title='{title}'")

        # Split into semantic chunks
        chunks = self.text_splitter.split_text(content)

        # Wrap each chunk as a LangChain Document with metadata
        lc_docs = [
            LCDocument(
                page_content=chunk,
                metadata={
                    "doc_id": str(doc_id),
                    "title": title,
                    "source": source or "unknown",
                    "chunk_index": i,
                    "total_chunks": len(chunks),
                },
            )
            for i, chunk in enumerate(chunks)
        ]

        # Add to ChromaDB — embeddings computed automatically
        self.vectorstore.add_documents(lc_docs)

        logger.info(f"Document id={doc_id} ingested — {len(chunks)} chunks stored")
        return len(chunks)

    def delete_document(self, doc_id: int) -> None:
        """Remove all chunks for a document from ChromaDB by doc_id metadata."""
        try:
            collection = self.vectorstore._collection
            results = collection.get(where={"doc_id": str(doc_id)})
            if results and results.get("ids"):
                collection.delete(ids=results["ids"])
                logger.info(f"Deleted {len(results['ids'])} chunks for doc_id={doc_id}")
        except Exception as e:
            logger.warning(f"Could not delete chunks for doc_id={doc_id}: {e}")

    # ── Retrieval + Generation ─────────────────────────────────────────────────

    def query(self, question: str) -> Tuple[str, List[str], int]:
        """
        Run the full RAG pipeline for a user question.

        Steps:
          1. Embed the question
          2. Retrieve top-K most similar chunks from ChromaDB
          3. Build a context string from retrieved chunks
          4. Send context + question to LLM
          5. Return answer, sources, chunk count

        Returns:
            (answer, source_titles, retrieved_chunk_count)
        """
        start_ms = int(time.time() * 1000)
        logger.info(f"RAG query: '{question[:80]}...'")

        # Step 1+2: Semantic retrieval
        retrieved_docs = self.vectorstore.similarity_search(
            query=question,
            k=TOP_K_RETRIEVAL,
        )

        if not retrieved_docs:
            return (
                "I don't have enough information in the knowledge base to answer that question.",
                [],
                0,
            )

        # Step 3: Build context from retrieved chunks
        context_parts = []
        for doc in retrieved_docs:
            title = doc.metadata.get("title", "Unknown")
            context_parts.append(f"[Source: {title}]\n{doc.page_content}")
        context = "\n\n---\n\n".join(context_parts)

        # Step 4: Generate answer
        prompt = RAG_PROMPT.format_messages(context=context, question=question)
        response = self.llm.invoke(prompt)
        answer = response.content.strip()

        # Collect unique source titles
        sources = list({doc.metadata.get("title", "Unknown") for doc in retrieved_docs})

        elapsed = int(time.time() * 1000) - start_ms
        logger.info(f"RAG query complete — {len(retrieved_docs)} chunks, {elapsed}ms")

        return answer, sources, len(retrieved_docs)

    # ── Stats ──────────────────────────────────────────────────────────────────

    def get_stats(self) -> dict:
        """Return basic stats about the vector store."""
        try:
            count = self.vectorstore._collection.count()
        except Exception:
            count = -1
        return {
            "total_chunks": count,
            "chroma_dir": CHROMA_PERSIST_DIR,
            "embedding_model": EMBEDDING_MODEL,
            "llm_model": LLM_MODEL,
        }


# ── Singleton ─────────────────────────────────────────────────────────────────
# Instantiated once at startup and shared across requests.
# Lazy init — only created when first imported.

_rag_service_instance: RAGService = None


def get_rag_service() -> RAGService:
    """Return (or create) the singleton RAGService instance."""
    global _rag_service_instance
    if _rag_service_instance is None:
        _rag_service_instance = RAGService()
    return _rag_service_instance
