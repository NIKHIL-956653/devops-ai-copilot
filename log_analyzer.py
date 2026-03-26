# log_analyzer.py
# PURPOSE: Phase 4 — CI/CD Log Analyzer
# Reads a failed pipeline log, detects the error,
# retrieves relevant pipeline context from FAISS,
# and suggests an exact fix using Gemini LLM.

import sys
import requests
sys.path.insert(0, ".")

from ingestion.retriever import load_vector_store, retrieve

# ─────────────────────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────────────────────
from dotenv import load_dotenv
import os
load_dotenv()
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
MODEL              = "google/gemini-2.5-flash-lite"
API_URL            = "https://openrouter.ai/api/v1/chat/completions"


# ─────────────────────────────────────────────────────────────
# ERROR PATTERN DETECTOR
# ─────────────────────────────────────────────────────────────

ERROR_PATTERNS = {
    "Docker credential error"     : ["unauthorized", "authentication required",
                                     "error getting credentials"],
    "ImagePullBackOff"            : ["ImagePullBackOff", "image pull"],
    "Maven build failure"         : ["BUILD FAILURE", "maven-compiler-plugin",
                                     "Failed to execute goal"],
    "Kubernetes deployment failed": ["kubectl", "rollout", "is not ready"],
    "SonarQube failure"           : ["SonarQube", "quality gate"],
    "Docker build failure"        : ["docker build", "failed to solve"],
    "NPM install failure"         : ["npm install", "npm ERR"],
    "Trivy scan failure"          : ["trivy", "vulnerability found"],
    "OOMKilled"                   : ["OOMKilled", "out of memory"],
    "YAML syntax error"           : ["yaml", "invalid", "mapping values"],
}


def detect_errors(log_text: str) -> list:
    """Scan log for known error patterns."""
    detected = []
    log_lower = log_text.lower()
    for error_type, keywords in ERROR_PATTERNS.items():
        for keyword in keywords:
            if keyword.lower() in log_lower:
                detected.append(error_type)
                break
    return list(set(detected)) if detected else ["Unknown error"]


def detect_failed_stage(log_text: str) -> str:
    """Try to find which pipeline stage failed."""
    import re
    patterns = [
        r"FATAL:\s*(.+?)\s*failed",
        r"stage\s*['\"](.+?)['\"]\s*failed",
        r"\[\s*(.+?)\s*\]\s*.*ERROR",
    ]
    for pattern in patterns:
        match = re.search(pattern, log_text, re.IGNORECASE)
        if match:
            return match.group(1).strip()
    return "Unknown stage"


# ─────────────────────────────────────────────────────────────
# LLM CALL
# ─────────────────────────────────────────────────────────────

def analyze_with_llm(log_text: str, errors: list,
                     failed_stage: str, context_chunks: list) -> str:
    """
    Send log + detected errors + pipeline context to Gemini.
    Ask for root cause and exact fix.
    """
    # Build context from retrieved chunks
    context = ""
    for i, chunk in enumerate(context_chunks, 1):
        context += f"\n--- Pipeline Reference {i}: "
        context += f"{chunk['source']} | {chunk['label']} ---\n"
        context += chunk["content"][:400]
        context += "\n"

    prompt = f"""You are a senior DevOps engineer and CI/CD expert.
A pipeline has failed. Analyze the log and provide a clear diagnosis and fix.

DETECTED ERRORS:
{', '.join(errors)}

FAILED STAGE:
{failed_stage}

FAILED LOG:
{log_text[:1000]}

RELEVANT PIPELINE CONTEXT FROM OUR CODEBASE:
{context}

Provide your response in this exact format:

ISSUE SUMMARY:
(what went wrong in simple words)

ROOT CAUSE:
(technical reason why it failed)

FIX:
(exact steps to fix it)

REFERENCE:
(which file/stage from the context is relevant)
"""

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type":  "application/json",
    }

    body = {
        "model": MODEL,
        "messages": [
            {"role": "user", "content": prompt}
        ]
    }

    response = requests.post(API_URL, headers=headers, json=body)

    if response.status_code != 200:
        return f"API Error: {response.status_code} — {response.text}"

    return response.json()["choices"][0]["message"]["content"]


# ─────────────────────────────────────────────────────────────
# MAIN ANALYZER
# ─────────────────────────────────────────────────────────────

def analyze_log(log_text: str, index, chunks: list) -> None:
    """Full pipeline log analysis."""

    print("\n" + "=" * 60)
    print("  DevOps AI Copilot — Log Analyzer")
    print("=" * 60)

    # Step 1: Detect errors
    errors       = detect_errors(log_text)
    failed_stage = detect_failed_stage(log_text)

    print(f"\n  Detected errors : {', '.join(errors)}")
    print(f"  Failed stage    : {failed_stage}")

    # Step 2: Build search query from errors
    search_query = f"{failed_stage} {' '.join(errors)}"
    print(f"\n  Searching knowledge base for: '{search_query}'...")

    # Step 3: Retrieve relevant chunks
    context_chunks = retrieve(search_query, index, chunks, top_k=5)
    print(f"  Found {len(context_chunks)} relevant pipeline references.")

    # Step 4: Analyze with LLM
    print("\n  Analyzing with AI...\n")
    answer = analyze_with_llm(log_text, errors, failed_stage, context_chunks)

    print("=" * 60)
    print(answer)
    print("=" * 60)


# ─────────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("  DevOps AI Copilot — Phase 4: CI/CD Log Analyzer")
    print("=" * 60)

    print("\n  Loading vector store...")
    index, chunks = load_vector_store()
    print(f"  Loaded {len(chunks)} chunks.\n")

    print("  Choose a log to analyze:")
    print("  1. Docker error log")
    print("  2. Maven error log")
    print("  3. Kubernetes error log")
    print("  4. Paste your own log")

    choice = input("\n  Enter choice (1-4): ").strip()

    log_files = {
        "1": "test_logs/docker_error.log",
        "2": "test_logs/maven_error.log",
        "3": "test_logs/k8s_error.log",
    }

    if choice in log_files:
        with open(log_files[choice], "r") as f:
            log_text = f.read()
    elif choice == "4":
        print("\n  Paste your log below.")
        print("  When done type 'END' on a new line:\n")
        lines = []
        while True:
            line = input()
            if line.strip() == "END":
                break
            lines.append(line)
        log_text = "\n".join(lines)
    else:
        print("  Invalid choice!")
        return

    analyze_log(log_text, index, chunks)


if __name__ == "__main__":
    main()