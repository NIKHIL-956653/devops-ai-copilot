# phase3_query.py
# PURPOSE: RAG Query System — Phase 3
# Takes a user question, retrieves relevant chunks from FAISS,
# sends them to Llama 3 via OpenRouter, returns intelligent answer.

import sys
import requests
sys.path.insert(0, ".")

from ingestion.retriever import load_vector_store, retrieve

# ─────────────────────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────────────────────
OPENROUTER_API_KEY = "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"   # paste your key here
MODEL              = "google/gemini-2.5-flash-lite-preview-09-2025"
API_URL            = "https://openrouter.ai/api/v1/chat/completions"


def ask(question: str, index, chunks: list) -> str:
    """
    1. Retrieve top 3 relevant chunks from FAISS
    2. Build a prompt with those chunks as context
    3. Send to Llama 3 via OpenRouter
    4. Return the answer
    """

    # Step 1: Retrieve relevant chunks
    results = retrieve(question, index, chunks, top_k=5)

    # Step 2: Build context from chunks
    context = ""
    for i, chunk in enumerate(results, 1):
        context += f"\n--- Source {i}: {chunk['source']} | {chunk['label']} ---\n"
        context += chunk["content"][:500]
        context += "\n"

    # Step 3: Build prompt
    prompt = f"""You are a DevOps AI assistant. 
You have been given relevant sections from real CI/CD pipeline files as context.
Answer the user question based ONLY on the context provided.
If the answer is not in the context, say "I could not find this in the pipeline files."

CONTEXT:
{context}

QUESTION:
{question}

ANSWER:"""

    # Step 4: Call OpenRouter API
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


def main():
    print("=" * 55)
    print("  DevOps AI Copilot — Phase 3: RAG Query System")
    print("=" * 55)

    print("\n  Loading vector store...")
    index, chunks = load_vector_store()
    print(f"  Loaded {len(chunks)} chunks from FAISS.\n")

    print("  Ask questions about your DevOps pipelines!")
    print("  Type 'exit' to quit.\n")

    while True:
        question = input("  Your question: ").strip()
        if question.lower() == "exit":
            print("\n  Goodbye!\n")
            break
        if not question:
            continue

        print("\n  Searching pipeline knowledge base...")
        answer = ask(question, index, chunks)

        print("\n" + "=" * 55)
        print("  Answer:")
        print("=" * 55)
        print(answer)
        print("=" * 55 + "\n")


if __name__ == "__main__":
    main()