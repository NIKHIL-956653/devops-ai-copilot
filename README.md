# DevOps AI Copilot 🤖

An intelligent RAG-based system that understands CI/CD pipelines and analyzes runtime failures to provide context-aware debugging and remediation.

---

## 🚀 Overview

DevOps AI Copilot is designed to reduce the time engineers spend debugging CI/CD failures by combining:

* Pipeline understanding (Jenkinsfiles, Kubernetes YAML, Docker configs)
* Semantic retrieval (FAISS + embeddings)
* LLM-based reasoning for intelligent answers and fixes

Instead of manually scanning logs and pipeline files, the system provides **direct, contextual insights** into failures.

---

## 🧠 Core Capabilities

* Understands CI/CD pipeline structure from source files
* Answers natural language questions about pipeline behavior
* Retrieves relevant pipeline stages using semantic search
* Analyzes failed logs and maps them to pipeline stages
* Suggests root cause and actionable fixes

---

## ⚙️ Tech Stack

* **Python**
* **Sentence Transformers (all-MiniLM-L6-v2)** — embeddings
* **FAISS** — vector database
* **OpenRouter (Gemma 3 / LLMs)** — response generation
* **RAG Architecture** — retrieval + reasoning pipeline

---

## 🧩 System Architecture

```
Pipeline Files (Jenkinsfile, YAML, Scripts)
                ↓
        Semantic Chunking
                ↓
        Embeddings (MiniLM)
                ↓
        FAISS Vector Store
                ↓
        Retrieval Engine
                ↓
        LLM (Gemma via OpenRouter)
                ↓
     Context-Aware Answers / Fixes
```

---

## 📁 Project Structure

```
devops-ai-copilot/
├── data/                  → DevOps project files
├── ingestion/             → data processing modules
├── vector_store/          → FAISS index
├── test_logs/             → sample CI/CD failure logs
├── main.py                → ingestion + embedding
├── phase3_query.py        → RAG query system
└── log_analyzer.py        → log analysis engine
```

---

## 🧪 Implementation Phases

### Phase 1 — Data Ingestion + Chunking ✅

* Parsed Jenkinsfiles, YAML, shell scripts
* Implemented semantic chunking by pipeline stages and config blocks
* Generated 66 meaningful chunks from 16 files

---

### Phase 2 — Embeddings + Vector Store ✅

* Converted chunks into embeddings using MiniLM
* Stored vectors in FAISS
* Enabled semantic similarity search

---

### Phase 3 — RAG Query System ✅

* Natural language queries mapped to relevant pipeline context
* Retrieved top-k chunks from FAISS
* LLM generates context-grounded responses

---

### Phase 4 — CI/CD Log Analyzer ✅

* Accepts failed pipeline logs
* Identifies error type and related pipeline stage
* Suggests root cause and fixes
* References exact pipeline files

---

## 💡 Example Queries

```
Which stage builds the Docker image?
Which projects use SonarQube?
How is the application deployed to Kubernetes?
```

---

## 🔍 Example Log Analysis

**Input:**

```
ERROR: failed to solve: error getting credentials
unauthorized: authentication required
```

**Output:**

```
Issue: Docker authentication failure
Stage: Docker Publish
Root Cause: Missing/invalid credentials
Fix:
- Verify registry credentials in Jenkins
- Use withDockerRegistry block
Reference: project-06/Jenkinsfile
```

---

## 🎯 Key Learning Outcomes

* Designed a complete RAG pipeline from scratch
* Applied semantic chunking for structured DevOps data
* Built and validated vector-based retrieval
* Integrated LLMs for context-aware reasoning
* Developed an AI system for real-world DevOps debugging

---

## 👨‍💻 Author

Nikhil — DevOps Engineer exploring GenAI
GitHub: https://github.com/NIKHIL-956653
