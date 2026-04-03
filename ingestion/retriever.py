# ingestion/retriever.py
# PURPOSE: Search the FAISS index and return the most relevant chunks
# for a given user question — NO LLM involved yet.

import faiss
import pickle
import numpy as np
from sentence_transformers import SentenceTransformer

MODEL_NAME  = "all-MiniLM-L6-v2"
INDEX_PATH  = "vector_store/index.faiss"
CHUNKS_PATH = "vector_store/chunks.pkl"


def load_vector_store(
    index_path="vector_store/index.faiss",
    chunks_path="vector_store/chunks.pkl"
):
    """Load FAISS index and chunks from disk."""
    index = faiss.read_index(index_path)
    with open(chunks_path, "rb") as f:
        chunks = pickle.load(f)
    return index, chunks


def retrieve(query: str, index, chunks: list, top_k: int = 3) -> list:
    """
    Convert question to vector, search FAISS, return top_k chunks.
    """
    model     = SentenceTransformer(MODEL_NAME)
    query_vec = np.array(model.encode([query]), dtype="float32")

    distances, indices = index.search(query_vec, top_k)

    results = []
    for dist, idx in zip(distances[0], indices[0]):
        chunk = chunks[idx].copy()
        chunk["score"] = round(float(dist), 4)
        results.append(chunk)

    return results


def print_results(query: str, results: list) -> None:
    """Pretty print the retrieved chunks."""
    print("\n" + "=" * 60)
    print(f"  Query: {query}")
    print("=" * 60)

    for i, chunk in enumerate(results, 1):
        print(f"\n  Result #{i}")
        print(f"  Source  : {chunk['source']}")
        print(f"  Type    : {chunk['type']}")
        print(f"  Label   : {chunk['label']}")
        print(f"  Score   : {chunk['score']} (lower = more relevant)")
        print(f"  Content :")
        print("-" * 60)
        print(chunk["content"][:300])
        print("-" * 60)


def retrieve_and_rerank(query: str, index, chunks: list,
                        top_k: int = 3) -> list:
    """
    Step 1: Retrieve top 10 chunks from FAISS
    Step 2: Rerank to get best top_k chunks

    Better than plain retrieve! 🔥
    """
    from ingestion.reranker import rerank

    # Use Hybrid Search instead of FAISS only!
    print(f"  Hybrid searching top 10 chunks...")
    initial_results = hybrid_search(query, index, chunks, top_k=10)

    # Rerank to get best top_k
    reranked_results = rerank(query, initial_results, top_k=top_k)
    return reranked_results


def hybrid_search(query: str, index, chunks: list, top_k: int = 10) -> list:
    """
    Hybrid Search = FAISS (semantic) + BM25 (keyword)
    Combines both scores for better retrieval!
    """
    from rank_bm25 import BM25Okapi
    import numpy as np

    # Step 1 — BM25 keyword search
    tokenized_chunks = [c["content"].lower().split() for c in chunks]
    bm25 = BM25Okapi(tokenized_chunks)
    tokenized_query = query.lower().split()
    bm25_scores = bm25.get_scores(tokenized_query)

    # Normalize BM25 scores 0 to 1
    if bm25_scores.max() > 0:
        bm25_scores = bm25_scores / bm25_scores.max()

    # Step 2 — FAISS semantic search
    model = SentenceTransformer(MODEL_NAME)
    query_vec = np.array(model.encode([query]), dtype="float32")
    distances, indices = index.search(query_vec, len(chunks))

    # Normalize FAISS scores 0 to 1
    faiss_scores = np.zeros(len(chunks))
    for dist, idx in zip(distances[0], indices[0]):
        if idx < len(chunks):
            faiss_scores[idx] = 1 / (1 + dist)

    # Step 3 — Combine scores
    # 50% FAISS + 50% BM25
    combined_scores = 0.5 * faiss_scores + 0.5 * bm25_scores

    # Step 4 — Get top_k results
    top_indices = combined_scores.argsort()[::-1][:top_k]

    results = []
    for idx in top_indices:
        chunk = chunks[idx].copy()
        chunk["score"] = float(combined_scores[idx])
        chunk["bm25_score"] = float(bm25_scores[idx])
        chunk["faiss_score"] = float(faiss_scores[idx])
        results.append(chunk)

    return results