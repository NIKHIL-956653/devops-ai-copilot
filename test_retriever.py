# test_retriever.py
# PURPOSE: Test retrieval quality with real DevOps questions.
# Run: python test_retriever.py

import sys
sys.path.insert(0, ".")

from ingestion.retriever import load_vector_store, retrieve, print_results

def main():
    print("Loading vector store...")
    index, chunks = load_vector_store()
    print(f"Loaded {len(chunks)} chunks from FAISS.\n")

    # Test queries — DevOps related
    test_queries = [
        "Which stage builds the Docker image?",
        "How is the application deployed to Kubernetes?",
        "What environment variables are configured?",
        "Which stage runs the security scan?",
        "What is the deployment namespace?",
    ]

    for query in test_queries:
        results = retrieve(query, index, chunks, top_k=3)
        print_results(query, results)
        input("\n  Press Enter for next query...")

if __name__ == "__main__":
    main()