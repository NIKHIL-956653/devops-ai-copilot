# app.py
# DevOps AI Copilot — Streamlit UI
# Run: streamlit run app.py

import os
import sys
import streamlit as st

MODEL = "qwen2.5:7b"
sys.path.insert(0, ".")

from ingestion.retriever import load_vector_store, retrieve
from phase3_query        import ask
from log_analyzer        import detect_errors, detect_failed_stage, analyze_with_llm

# ─────────────────────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title = "DevOps AI Copilot",
    page_icon  = "🤖",
    layout     = "wide"
)

# ─────────────────────────────────────────────────────────────
# LOAD VECTOR STORE ONCE
# ─────────────────────────────────────────────────────────────
@st.cache_resource
def load_store(domain="DevOps"):
    if domain == "DevOps":
        return load_vector_store(
            index_path="vector_store/devops/index.faiss",
            chunks_path="vector_store/devops/chunks.pkl"
        )
    elif domain == "MLOps":
        return load_vector_store(
            index_path="vector_store/mlops/index.faiss",
            chunks_path="vector_store/mlops/chunks.pkl"
        )
    else:
        return load_vector_store()

# ─────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("🤖 DevOps AI Copilot")
    st.markdown("---")
    st.markdown("### How to use")
    st.markdown("""
**Ask Questions tab:**
- Type any question about your pipelines
- Click Ask
- Get AI answer with sources

**Analyze Logs tab:**
- Paste your failed CI/CD log
- Click Analyze
- Get root cause and fix
""")
    st.markdown("---")
    st.markdown("### Domain")
    domain = st.selectbox(
        "Select domain:",
        ["DevOps", "MLOps", "Both"]
    )

    st.markdown("---")
    st.markdown("### LLM Settings")
    llm_choice = st.selectbox(
        "Choose LLM:",
        ["Ollama (Local)", "OpenRouter"]
    )

    if llm_choice == "Ollama (Local)":
        st.success("Model: qwen2.5:7b")
        st.info("Running locally - No API key needed!")

    else:
        api_key = st.text_input(
            "Enter API Key:",
            type="password",
            placeholder="sk-or-v1-..."
        )
        if api_key:
            os.environ["OPENROUTER_API_KEY"] = api_key
            st.success("API key set!")
        else:
            st.warning("Please enter API key!")

        st.markdown("[Get free API key](https://openrouter.ai)")

    st.caption("Built with RAG + FAISS + Reranking")

index, chunks = load_store(domain)

with st.sidebar:
    st.markdown("### Knowledge Base")
    st.success(f"✅ {len(chunks)} chunks loaded")

# ─────────────────────────────────────────────────────────────
# MAIN TITLE
# ─────────────────────────────────────────────────────────────
if domain == "DevOps":
    st.title("🤖 DevOps AI Copilot")
    st.caption("Ask questions about your DevOps pipelines")
elif domain == "MLOps":
    st.title("🧠 MLOps AI Copilot")
    st.caption("Ask questions about your MLOps pipelines")
else:
    st.title("🤖 DevOps + MLOps AI Copilot")
    st.caption("Ask questions about DevOps and MLOps pipelines")
st.markdown("---")

# ─────────────────────────────────────────────────────────────
# TABS
# ─────────────────────────────────────────────────────────────
tab1, tab2 = st.tabs(["💬 Ask Questions", "🔍 Analyze Logs"])


# ─────────────────────────────────────────────────────────────
# TAB 1 — ASK QUESTIONS
# ─────────────────────────────────────────────────────────────
with tab1:
    st.subheader("Ask anything about your pipelines")

    question = st.text_input(
        "Your question:",
        placeholder="Which stage builds the Docker image?"
    )

    show_sources = st.checkbox("Show retrieved sources", value=False)

    if st.button("Ask", type="primary", key="ask_btn"):
        if not question.strip():
            st.warning("Please enter a question!")
        else:
            with st.spinner("Searching knowledge base and generating answer..."):
                # Get answer
                answer = ask(question, index, chunks, llm_choice)

                # Get sources
                results = retrieve(question, index, chunks, top_k=3)
                sources = results

            # Show metrics
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Model", MODEL)
            col2.metric("Chunks Used", len(results))
            col3.metric("Domain", domain)
            col4.metric("LLM", llm_choice)

            # Show answer
            st.markdown("### Answer")
            st.success(answer)

            # RAG Transparency
            if show_sources:
                st.markdown("### Retrieved Sources")
                for i, source in enumerate(results, 1):
                    rerank = source.get('rerank_score', 0)
                    quality = "🟢 Strong" if rerank > 0 else "🟡 Weak" if rerank > -10 else "🔴 Poor"
                    with st.expander(
                        f"Source {i} — {source['source']} | {quality}"
                    ):
                        st.code(source["content"][:400])
                        st.caption(f"Rerank Score: {rerank:.3f}")

    # Example questions
    st.markdown("---")
    st.markdown("#### Example Questions")
    examples = [
        "Which stage builds the Docker image?",
        "What registry is used in project-06?",
        "Which projects use SonarQube?",
        "What is the deployment namespace?",
        "Which stage runs the security scan?",
    ]
    for example in examples:
        if st.button(example, key=f"ex_{example}"):
            st.session_state["question"] = example


# ─────────────────────────────────────────────────────────────
# TAB 2 — LOG ANALYZER
# ─────────────────────────────────────────────────────────────
with tab2:
    st.subheader("Analyze your failed CI/CD logs")

    # Input method
    input_method = st.radio(
        "Input method:",
        ["Paste log", "Upload log file"],
        horizontal=True
    )

    log_text = ""

    if input_method == "Paste log":
        log_text = st.text_area(
            "Paste your failed log here:",
            height=200,
            placeholder="Paste your Jenkins/K8s failed log here..."
        )
    else:
        uploaded = st.file_uploader(
            "Upload log file",
            type=["log", "txt"]
        )
        if uploaded:
            log_text = uploaded.read().decode("utf-8")
            st.success(f"File uploaded: {uploaded.name}")
            with st.expander("Preview log"):
                st.code(log_text[:500])

    if st.button("Analyze Log", type="primary", key="analyze_btn"):
        if not log_text.strip():
            st.warning("Please paste a log or upload a file!")
        else:
            with st.spinner("Detecting errors and analyzing..."):
                # Detect errors
                errors       = detect_errors(log_text)
                failed_stage = detect_failed_stage(log_text)

                # Retrieve context
                search_query   = f"{failed_stage} {' '.join(errors)}"
                context_chunks = retrieve(search_query, index, chunks, top_k=5)

                # Get AI analysis
                analysis = analyze_with_llm(
                    log_text, errors, failed_stage, context_chunks
                )

            # Show detection results
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("### Detected Errors")
                for error in errors:
                    st.error(f"❌ {error}")
            with col2:
                st.markdown("### Failed Stage")
                st.warning(f"⚠️ {failed_stage}")

            # Show metrics
            col1, col2, col3 = st.columns(3)
            col1.metric("Errors Found", len(errors))
            col2.metric("Chunks Used", len(context_chunks))
            col3.metric("Domain", domain)

            # Show analysis
            st.markdown("### AI Analysis")
            st.info(analysis)

            # Show pipeline references
            st.markdown("### Pipeline References Used")
            for i, chunk in enumerate(context_chunks, 1):
                with st.expander(
                    f"Reference {i} — {chunk['source']} | {chunk['label']}"
                ):
                    st.code(chunk["content"][:400])