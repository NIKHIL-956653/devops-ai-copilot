# phase3_query.py
# RAG Query System — using Ollama (local LLM)

import sys
import ollama
sys.path.insert(0, ".")

from dotenv import load_dotenv
from ingestion.retriever import load_vector_store, retrieve, retrieve_and_rerank

load_dotenv()

MODEL = "qwen2.5:7b"


def ask(question: str, index, chunks: list) -> str:
    # Step 1: Retrieve and rerank chunks
    results = retrieve_and_rerank(question, index, chunks, top_k=3)

    # Step 2: Filter irrelevant chunks
    results = [r for r in results if r.get("rerank_score", 0) > 0]

    if not results:
        return "I could not find relevant information in the pipeline files."

    # Step 3: Build context
    context = ""
    for i, chunk in enumerate(results, 1):
        context += f"\n--- Source {i}: {chunk['source']} | {chunk['label']} ---\n"
        context += chunk["content"][:500]
        context += "\n"

    # Step 4: Build prompt
    prompt = f"""You are a DevOps AI assistant.
You have been given relevant sections from real CI/CD pipeline files as context.
Answer the user question based ONLY on the context provided.
If the answer is not in the context, say "I could not find this in the pipeline files."

CONTEXT:
{context}

QUESTION:
{question}

ANSWER:"""

    # Step 5: Call Ollama
    client = ollama.Client(host="http://localhost:11434")
    response = client.chat(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}]
    )

    return response["message"]["content"]


def main():
    print("=" * 55)
    print("  DevOps AI Copilot - Phase 3: RAG Query System")
    print("  Running on Ollama (local) - No API key needed!")
    print("=" * 55)

    print("\n  Loading vector store...")
    index, chunks = load_vector_store()
    print(f"  Loaded {len(chunks)} chunks.\n")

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