# frontend/app.py
# Streamlit frontend — connects exclusively to the Flask REST API.
# Run: streamlit run frontend/app.py

import streamlit as st
import requests
import json
import os
from datetime import datetime

# ── Config ─────────────────────────────────────────────────────────────────────
API_BASE = os.getenv("API_BASE_URL", "http://localhost:5000/api")

st.set_page_config(
    page_title="RAG Knowledge Assistant",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── API Helpers ────────────────────────────────────────────────────────────────

def api_get(path: str, params: dict = None) -> dict | None:
    """Make a GET request to the Flask API."""
    try:
        r = requests.get(f"{API_BASE}{path}", params=params, timeout=30)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot connect to the Flask API. Is it running on port 5000?")
        return None
    except Exception as e:
        st.error(f"API error: {e}")
        return None


def api_post(path: str, body: dict) -> dict | None:
    """Make a POST request to the Flask API."""
    try:
        r = requests.post(
            f"{API_BASE}{path}",
            json=body,
            headers={"Content-Type": "application/json"},
            timeout=60,
        )
        data = r.json()
        if not r.ok:
            st.error(f"API error: {data.get('error', 'Unknown error')}")
            return None
        return data
    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot connect to the Flask API. Is it running on port 5000?")
        return None
    except Exception as e:
        st.error(f"Request failed: {e}")
        return None


def api_delete(path: str) -> bool:
    """Make a DELETE request to the Flask API."""
    try:
        r = requests.delete(f"{API_BASE}{path}", timeout=10)
        return r.ok
    except Exception:
        return False


# ── Sidebar ────────────────────────────────────────────────────────────────────

with st.sidebar:
    st.title("🧠 RAG Assistant")
    st.caption("Powered by LangChain + ChromaDB + GPT-4o")
    st.divider()

    # System stats
    stats = api_get("/stats")
    if stats and stats.get("data"):
        d = stats["data"]
        rag = d.get("rag", {})
        st.metric("Vector Chunks", rag.get("total_chunks", "—"))
        st.metric("Embedding Model", rag.get("embedding_model", "—"))
        st.metric("LLM Model", rag.get("llm_model", "—"))
        st.metric("Environment", d.get("environment", "—"))
    else:
        st.warning("API offline")

    st.divider()
    page = st.radio(
        "Navigate",
        ["💬 Ask a Question", "📄 Manage Documents", "📋 Query History"],
        label_visibility="collapsed",
    )


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 1 — Ask a Question
# ══════════════════════════════════════════════════════════════════════════════

if page == "💬 Ask a Question":
    st.title("💬 Ask the Knowledge Base")
    st.caption("Questions are answered using only the documents you've ingested.")

    with st.form("question_form", clear_on_submit=False):
        question = st.text_area(
            "Your question",
            placeholder="What does the document say about...?",
            height=100,
        )
        submitted = st.form_submit_button("🔍 Ask", use_container_width=True, type="primary")

    if submitted:
        if not question.strip():
            st.warning("Please enter a question.")
        else:
            with st.spinner("Thinking..."):
                result = api_post("/queries", {"question": question})

            if result and result.get("data"):
                d = result["data"]

                # Answer box
                st.success("Answer")
                st.markdown(f"> {d['answer']}")

                # Metadata columns
                col1, col2, col3 = st.columns(3)
                col1.metric("Chunks Retrieved", d.get("retrieved_chunks", 0))
                col2.metric("Latency", f"{d.get('latency_ms', 0)} ms")
                col3.metric("Model", d.get("model_used", "—"))

                # Sources
                sources = d.get("sources", [])
                if sources:
                    st.info(f"📚 Sources: {', '.join(sources)}")
                else:
                    st.warning("No source documents matched this query.")

    # Recent queries preview
    st.divider()
    st.subheader("Recent Queries")
    recent = api_get("/queries", params={"per_page": 5})
    if recent and recent.get("data", {}).get("queries"):
        for q in recent["data"]["queries"]:
            with st.expander(f"🕐 {q['question'][:80]}..."):
                st.write(f"**Answer:** {q['answer'] or 'N/A'}")
                st.write(f"**Sources:** {', '.join(q.get('sources', [])) or 'None'}")
                ts = q.get("created_at", "")[:19].replace("T", " ")
                st.caption(f"Asked at {ts} — {q.get('latency_ms', '?')}ms")
    else:
        st.info("No queries yet. Ask a question above!")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 2 — Manage Documents
# ══════════════════════════════════════════════════════════════════════════════

elif page == "📄 Manage Documents":
    st.title("📄 Document Management")
    st.caption("Add documents to the knowledge base. They are immediately indexed for RAG.")

    tab1, tab2 = st.tabs(["➕ Add Document", "📋 All Documents"])

    # ── Add Document Tab ──────────────────────────────────────────────────────
    with tab1:
        with st.form("add_doc_form", clear_on_submit=True):
            st.subheader("Add New Document")
            title = st.text_input("Title *", placeholder="e.g. Q1 Sales Report")
            source = st.text_input("Source (optional)", placeholder="e.g. https://example.com or internal")
            content = st.text_area(
                "Content *",
                placeholder="Paste the full document text here...",
                height=250,
            )
            submit_doc = st.form_submit_button("📥 Ingest Document", type="primary", use_container_width=True)

        if submit_doc:
            if not title.strip() or not content.strip():
                st.error("Title and Content are required.")
            else:
                with st.spinner("Ingesting into knowledge base..."):
                    result = api_post("/documents", {
                        "title": title,
                        "content": content,
                        "source": source or None,
                    })

                if result and result.get("data"):
                    d = result["data"]
                    st.success(f"✅ Document ingested! Created {d.get('chunk_count', 0)} chunks.")
                    st.json(d)

    # ── All Documents Tab ─────────────────────────────────────────────────────
    with tab2:
        st.subheader("Ingested Documents")

        docs_resp = api_get("/documents", params={"per_page": 50})
        if docs_resp and docs_resp.get("data"):
            docs = docs_resp["data"].get("documents", [])
            total = docs_resp["data"].get("total", 0)

            st.caption(f"{total} document(s) in knowledge base")

            if docs:
                for doc in docs:
                    with st.expander(f"📄 [{doc['id']}] {doc['title']} {'✅' if doc['is_indexed'] else '⚠️'}"):
                        col1, col2 = st.columns([3, 1])
                        with col1:
                            st.write(f"**Source:** {doc.get('source') or '—'}")
                            st.write(f"**Chunks:** {doc.get('chunk_count', 0)}")
                            ts = doc.get("created_at", "")[:19].replace("T", " ")
                            st.caption(f"Added: {ts}")
                            st.write("**Preview:**")
                            st.write(doc["content"][:300] + ("..." if len(doc["content"]) > 300 else ""))
                        with col2:
                            if st.button("🗑️ Delete", key=f"del_{doc['id']}", type="secondary"):
                                if api_delete(f"/documents/{doc['id']}"):
                                    st.success("Deleted!")
                                    st.rerun()
                                else:
                                    st.error("Delete failed.")
            else:
                st.info("No documents yet. Add one in the 'Add Document' tab.")
        else:
            st.info("No documents yet.")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 3 — Query History
# ══════════════════════════════════════════════════════════════════════════════

elif page == "📋 Query History":
    st.title("📋 Query History")
    st.caption("Full audit log of all questions asked through the RAG pipeline.")

    logs_resp = api_get("/queries", params={"per_page": 50})
    if logs_resp and logs_resp.get("data"):
        logs = logs_resp["data"].get("queries", [])
        total = logs_resp["data"].get("total", 0)

        st.caption(f"{total} total queries")

        if logs:
            # Summary metrics
            successful = sum(1 for q in logs if q.get("success"))
            avg_latency = sum(q.get("latency_ms", 0) for q in logs if q.get("latency_ms")) // max(len(logs), 1)

            col1, col2, col3 = st.columns(3)
            col1.metric("Total Queries", total)
            col2.metric("Success Rate", f"{successful}/{len(logs)}")
            col3.metric("Avg Latency", f"{avg_latency} ms")

            st.divider()

            for log in logs:
                status = "✅" if log.get("success") else "❌"
                ts = log.get("created_at", "")[:19].replace("T", " ")
                label = f"{status} [{log['id']}] {log['question'][:70]}..."

                with st.expander(label):
                    st.write(f"**Question:** {log['question']}")
                    if log.get("answer"):
                        st.write(f"**Answer:** {log['answer']}")
                    sources = log.get("sources", [])
                    if sources:
                        st.write(f"**Sources:** {', '.join(sources)}")
                    col1, col2, col3 = st.columns(3)
                    col1.metric("Chunks", log.get("retrieved_chunks", 0))
                    col2.metric("Latency", f"{log.get('latency_ms', '?')} ms")
                    col3.metric("Model", log.get("model_used", "—"))
                    if log.get("error_message"):
                        st.error(f"Error: {log['error_message']}")
                    st.caption(f"Logged at {ts}")

                    if st.button("🗑️ Delete Log", key=f"del_q_{log['id']}"):
                        if api_delete(f"/queries/{log['id']}"):
                            st.success("Deleted!")
                            st.rerun()
        else:
            st.info("No queries yet. Go ask a question!")
    else:
        st.info("No query history available.")

# Footer
st.divider()
st.caption("RAG Full-Stack App · Flask + ChromaDB + LangChain + Streamlit")
