# test_retriever.py
# PURPOSE: Test retrieval + reranking quality

import sys
sys.path.insert(0, ".")

from ingestion.retriever import load_vector_store, retrieve_and_rerank

def main():
    print("Loading vector store...")
    index, chunks = load_vector_store()
    print(f"Loaded {len(chunks)} chunks from FAISS.\n")

    test_queries = [
        "Which stage builds the Docker image?",
        "How is the application deployed to Kubernetes?",
        "What environment variables are configured?",
        "Which stage runs the security scan?",
        "What is the deployment namespace?",
    ]

    for query in test_queries:
        results = retrieve_and_rerank(query, index, chunks, top_k=3)
        
        print("\n" + "=" * 60)
        print(f"  Query: {query}")
        print("=" * 60)

        for i, chunk in enumerate(results, 1):
            print(f"\n  Result #{i}")
            print(f"  Source      : {chunk['source']}")
            print(f"  Label       : {chunk['label']}")
            print(f"  FAISS Score : {chunk.get('score', 'N/A')}")
            print(f"  Rerank Score: {chunk.get('rerank_score', 'N/A')}")
            print(f"  Content:")
            print("-" * 60)
            print(chunk["content"][:300])
            print("-" * 60)

        input("\n  Press Enter for next query...")

if __name__ == "__main__":
    main()