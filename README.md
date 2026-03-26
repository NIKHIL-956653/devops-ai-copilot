README.md — What It Is
A README is the front page of your GitHub repository. When anyone visits your repo, first thing they see is the README.

Why It Matters
Recruiter visits your GitHub    
        ↓
Opens devops-ai-copilot repo
        ↓
Reads README
        ↓
Decides if you are worth
interviewing in 30 seconds!

Let Me Write It For You!
Create the file first:
powershellNew-Item README.md -ItemType File
Then open it and paste this:
markdown# DevOps AI Copilot 🤖

An intelligent RAG-based AI system that understands 
CI/CD pipelines and analyzes failed logs to suggest fixes.

## What It Does

- Reads and understands your DevOps pipeline files
- Answers questions in plain English about your pipelines
- Analyzes failed CI/CD logs and suggests exact fixes
- References your actual pipeline files in every answer

## Tech Stack

- Python
- Sentence Transformers (all-MiniLM-L6-v2)
- FAISS (Vector Store)
- Google Gemini (via OpenRouter)
- LangChain concepts (RAG pipeline)

## Project Structure
```
devops-ai-copilot/
├── data/                  → DevOps project files
│   ├── project-06/        → CI/CD Pipeline project
│   ├── project-38/        → FullStack Blogging App
│   └── project-39/        → Wanderlust 3-Tier App
├── ingestion/
│   ├── file_loader.py     → Loads pipeline files
│   ├── chunker.py         → Semantic chunking
│   ├── embedder.py        → Vector embeddings
│   └── retriever.py       → FAISS search
├── vector_store/          → FAISS index (auto-generated)
├── test_logs/             → Sample failed CI/CD logs
├── main.py                → Phase 1+2: Ingest + Embed
├── phase3_query.py        → Phase 3: RAG Query System
└── log_analyzer.py        → Phase 4: Log Analyzer
```

## Phases Built

### Phase 1 — Data Ingestion + Chunking ✅
- Loads Jenkinsfiles, YAML, Shell scripts, Dockerfiles
- Smart semantic chunking (not fixed size)
- 16 files → 66 meaningful chunks

### Phase 2 — Embeddings + Vector Store ✅
- Converts chunks to vectors using sentence-transformers
- Stores in FAISS index for similarity search
- 66 vectors stored and validated

### Phase 3 — RAG Query System ✅
- Ask questions in plain English
- Retrieves relevant pipeline chunks
- Gemini LLM generates intelligent answers

### Phase 4 — CI/CD Log Analyzer ✅
- Paste any failed Jenkins/K8s log
- AI detects error type automatically
- Suggests exact fix with code examples
- References your actual pipeline files

## Example Queries
```
"Which stage builds the Docker image?"
"What registry is used in project-06?"
"Which projects use SonarQube?"
"What is the deployment namespace?"
```

## Example Log Analysis

Input — paste a failed log:
```
ERROR: failed to solve: error getting credentials
error: unauthorized: authentication required
FATAL: Docker Publish failed
```

Output — AI responds:
```
ISSUE: Docker credential authentication failed
ROOT CAUSE: jfrog_cred secret misconfigured
FIX: Verify credentials in Jenkins
     Wrap docker build in withDockerRegistry block
REFERENCE: project-06/Jenkinsfile → stage: Docker Publish
```

## Setup
```bash
# Clone the repo
git clone https://github.com/NIKHIL-956653/devops-ai-copilot.git
cd devops-ai-copilot

# Create virtual environment
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Add your API key
cp .env.example .env
# Edit .env and add your OpenRouter API key

# Add your DevOps project files to data/
# Then run
python main.py          # Build knowledge base
python phase3_query.py  # Ask questions
python log_analyzer.py  # Analyze logs
```

## What I Learned

- RAG pipeline architecture from scratch
- Semantic chunking strategies for DevOps files
- Vector embeddings and similarity search
- FAISS vector database
- LLM integration via API
- Real-world AI application development

## Author

Nikhil — DevOps Engineer learning Gen AI
GitHub: https://github.com/NIKHIL-956653
