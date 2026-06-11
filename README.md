# DevOps AI Copilot

An intelligent RAG-based system that understands CI/CD pipelines and analyzes runtime failures to provide context-aware debugging and remediation.

---

## Overview

DevOps AI Copilot reduces the time engineers spend debugging CI/CD failures by combining:

- Pipeline understanding (Jenkinsfiles, Kubernetes YAML, Docker configs, shell scripts)
- Hybrid semantic retrieval (FAISS + BM25 + sentence-transformers embeddings)
- LLM-based reasoning via OpenRouter for intelligent answers and fixes

Instead of manually scanning logs and pipeline files, the system provides **direct, contextual insights** into failures — referencing exact source files and pipeline stages.

---

## Core Capabilities

- Understands CI/CD pipeline structure from raw DevOps source files
- Answers natural language questions about pipeline behavior
- Hybrid search (BM25 + FAISS) for higher retrieval accuracy
- Analyzes failed CI/CD logs and maps errors to pipeline stages
- Suggests root cause and actionable fixes with source references
- Detects 10+ error categories including Docker, Maven, Kubernetes, SonarQube, Trivy, OOMKilled, and more
- Domain-aware error pattern mapping for correct root cause prioritization

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` (local, no API key) |
| Vector Store | FAISS (`IndexFlatL2`) |
| Keyword Search | BM25 (hybrid retrieval) |
| LLM | `google/gemini-2.5-flash-lite` via OpenRouter |
| Language | Python |

---

## System Architecture

```
Pipeline Files (Jenkinsfile, YAML, .sh, Dockerfile)
                    ↓
          Semantic Chunking
       (stage-aware / kind-aware)
                    ↓
     Embeddings (all-MiniLM-L6-v2)
                    ↓
    FAISS Vector Store  +  BM25 Index
                    ↓
        Hybrid Retrieval (top-k)
                    ↓
    LLM (Gemini via OpenRouter)
                    ↓
    Context-Aware Answers / Fixes
```

---

## Project Structure

```
devops-log-analyzer/
├── data/                  → Raw DevOps project files (Jenkinsfiles, YAMLs, scripts)
├── ingestion/
│   ├── file_loader.py     → Walks data/ and loads supported file types
│   ├── chunker.py         → Semantic chunker (stage-aware, kind-aware)
│   ├── embedder.py        → Embeds chunks → FAISS index
│   └── retriever.py       → Loads index + hybrid BM25/FAISS search
├── vector_store/          → Persisted index.faiss + chunks.pkl
├── test_logs/             → Sample CI/CD failure logs for Phase 4
├── main.py                → Phase 1+2: Ingest, chunk, and embed data files
├── phase3_query.py        → Phase 3: Interactive RAG Q&A REPL
├── log_analyzer.py        → Phase 4: CI/CD log failure analyzer
└── test_retriever.py      → Retrieval quality tests (5 DevOps queries)
```

---

## Implementation Phases

### Phase 1 — Data Ingestion + Chunking

- Parsed Jenkinsfiles, Kubernetes YAMLs, shell scripts, Dockerfiles
- Semantic chunking: Jenkinsfiles split by `stage()` blocks, YAMLs by `---` boundaries, scripts by function definitions
- Generated meaningful chunks from real DevOps project files

### Phase 2 — Embeddings + Vector Store

- Converted chunks into dense vectors using `all-MiniLM-L6-v2`
- Stored in FAISS `IndexFlatL2` (persisted to `vector_store/`)
- Enabled fast semantic similarity search

### Phase 3 — RAG Query System

- Natural language queries mapped to relevant pipeline context
- Hybrid BM25 + FAISS retrieval for higher accuracy
- LLM generates context-grounded responses with exact source file references

### Phase 4 — CI/CD Log Analyzer

- Accepts failed pipeline log files
- Detects error type via 10+ keyword pattern categories
- Domain rules ensure correct root cause prioritization
- LLM suggests structured fix with reference to relevant config file

---

## Error Categories Detected

- Docker build / push failures
- Maven compile / test failures
- Kubernetes deployment errors
- SonarQube quality gate failures
- NPM / Node dependency errors
- Trivy security scan findings
- OOMKilled (out of memory)
- YAML syntax errors
- Network / connectivity issues
- Authentication failures

---

## LLM Response Format

```
1. ISSUE SUMMARY  — what went wrong
2. ROOT CAUSE     — why it happened
3. FIX            — concrete remediation steps
4. REFERENCE      — relevant config file or documentation pointer
```

---

## Setup

**1. Install dependencies**

```bash
pip install faiss-cpu sentence-transformers requests python-dotenv pyyaml numpy
```

**2. Create a `.env` file**

```
OPENROUTER_API_KEY=your_key_here
```

**3. Run**

```bash
# Ingest and embed data files
python main.py

# Query the knowledge base interactively
python phase3_query.py

# Analyze a CI/CD log file
python log_analyzer.py

# Run retrieval quality tests
python test_retriever.py
```

---

## Supported File Types

Extensions: `.yaml`, `.yml`, `.sh`, `.env`, `.groovy`
Filenames: `Jenkinsfile`, `Dockerfile`

---

## Example Queries

```
Which stage builds the Docker image?
Which projects use SonarQube?
How is the application deployed to Kubernetes?
What does the Maven build stage do?
```

---

## Example Log Analysis

**Input log:**
```
ERROR: failed to solve: error getting credentials
unauthorized: authentication required
```

**Output:**
```
ISSUE SUMMARY: Docker registry authentication failure during image push
ROOT CAUSE: Missing or expired credentials for the container registry
FIX:
  - Verify registry credentials are configured in Jenkins credentials store
  - Use withDockerRegistry() block in your Jenkinsfile pipeline stage
  - Ensure the service account has push permissions on the registry
REFERENCE: project-06/Jenkinsfile → Docker Publish stage
```

---

## Author

Nikhil — DevOps Engineer exploring GenAI  
GitHub: [NIKHIL-956653](https://github.com/NIKHIL-956653)
