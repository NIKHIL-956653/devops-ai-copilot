# log_analyzer.py
# PURPOSE: Phase 4 — CI/CD Log Analyzer

import os
import sys
import re
import ollama
sys.path.insert(0, ".")

from dotenv import load_dotenv
from ingestion.retriever import load_vector_store, retrieve, retrieve_and_rerank
from rules import DEVOPS_RULES

load_dotenv()

MODEL = "qwen2.5:7b"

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
    detected = []
    log_lower = log_text.lower()
    for error_type, keywords in ERROR_PATTERNS.items():
        for keyword in keywords:
            if keyword.lower() in log_lower:
                detected.append(error_type)
                break
    return list(set(detected)) if detected else ["Unknown error"]


def detect_failed_stage(log_text: str) -> str:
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

    # Check if we have good context
    has_context = len(context_chunks) > 0 and any(
        c.get("rerank_score", 0) > -10 for c in context_chunks
    )

    context = ""
    if has_context:
        for i, chunk in enumerate(context_chunks, 1):
            context += f"\n--- Pipeline Reference {i}: "
            context += f"{chunk['source']} | {chunk['label']} ---\n"
            context += chunk["content"][:400]
            context += "\n"
        context_instruction = "Use the pipeline context below to answer."
    else:
        context_instruction = """No specific pipeline files found.
Use your domain expertise and the rules below to diagnose."""

    prompt = f"""You are a senior DevOps and MLOps engineer.
Diagnose like an expert - pick the MOST LIKELY cause, not all possibilities.

{DEVOPS_RULES}

STRICT OUTPUT RULES:
- Pick TOP 1 root cause based on error pattern mapping
- Only add secondary cause if confidence is Medium
- NEVER list 3+ causes
- Be concise - answer like senior engineer in interview
- Max 3 lines per section

SIGNAL ANALYSIS:
- Map detected errors to error patterns above
- Use signals (empty logs, exit codes, error type) to prioritize
- Public image + auth error = config issue NOT credentials

DETECTED ERRORS: {', '.join(errors)}
FAILED STAGE: {failed_stage}
FAILED LOG:
{log_text[:1000]}

PIPELINE CONTEXT:
{context if context else "No files found. Use domain knowledge."}

RESPOND IN THIS EXACT FORMAT:

ROOT CAUSE (most likely):
(1-2 sentences max)

WHY:
(map to specific signal from log)

HOW TO CONFIRM:
(1-2 exact commands only)

FIX:
(2-3 exact steps)

PREVENTION:
(1-2 lines)

CONFIDENCE: High/Medium/Low
"""

    ollama_host = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    client = ollama.Client(host=ollama_host)
    response = client.chat(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}]
    )

    return response["message"]["content"]


# ─────────────────────────────────────────────────────────────
# MAIN ANALYZER
# ─────────────────────────────────────────────────────────────

def analyze_log(log_text: str, index, chunks: list) -> None:
    print("\n" + "=" * 60)
    print("  DevOps AI Copilot — Log Analyzer")
    print("=" * 60)

    errors       = detect_errors(log_text)
    failed_stage = detect_failed_stage(log_text)

    print(f"\n  Detected errors : {', '.join(errors)}")
    print(f"  Failed stage    : {failed_stage}")

    search_query   = f"{failed_stage} {' '.join(errors)}"
    print(f"\n  Searching knowledge base for: '{search_query}'...")

    context_chunks = retrieve_and_rerank(search_query, index, chunks, top_k=3)
    print(f"  Found {len(context_chunks)} relevant pipeline references.")

    print("\n  Analyzing with AI...\n")
    answer = analyze_with_llm(log_text, errors, failed_stage, context_chunks)

    print("=" * 60)
    print(answer)
    print("=" * 60)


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