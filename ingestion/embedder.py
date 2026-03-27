# ingestion/embedder.py
# PURPOSE: Convert text chunks into vector embeddings and store in FAISS.

import faiss
import numpy as np
import pickle
import os
from sentence_transformers import SentenceTransformer

MODEL_NAME  = "all-MiniLM-L6-v2"   # small, fast, good quality
INDEX_PATH  = "vector_store/index.faiss"
CHUNKS_PATH = "vector_store/chunks.pkl"


def build_vector_store(
    chunks: list,
    index_path: str = "vector_store/index.faiss",
    chunks_path: str = "vector_store/chunks.pkl"
) -> None:
    """
    Takes all chunks, embeds them, stores in FAISS index.
    Saves both the index and the original chunks to disk.
    """
    print("\n  Loading embedding model...")
    model = SentenceTransformer(MODEL_NAME)

    # Extract just the text content from each chunk
    texts = [c["content"] for c in chunks]

    print(f"  Embedding {len(texts)} chunks...")
    embeddings = model.encode(texts, show_progress_bar=True)

    # Convert to float32 (required by FAISS)
    embeddings = np.array(embeddings, dtype="float32")

    # Build FAISS index
    dimension = embeddings.shape[1]
    index     = faiss.IndexFlatL2(dimension)
    index.add(embeddings)

    print(f"  FAISS index built — {index.ntotal} vectors stored.")

    # Save to disk
    os.makedirs(os.path.dirname(index_path), exist_ok=True)
    faiss.write_index(index, index_path)
    with open(chunks_path, "wb") as f:
        pickle.dump(chunks, f)

    print(f"  Saved index  -> {index_path}")
    print(f"  Saved chunks -> {chunks_path}")


def load_vector_store():
    """Load FAISS index and chunks from disk."""
    index  = faiss.read_index(INDEX_PATH)
    with open(CHUNKS_PATH, "rb") as f:
        chunks = pickle.load(f)
    return index, chunks


def search(query: str, index, chunks: list, top_k: int = 3) -> list:
    """
    Search the vector store for chunks most similar to the query.
    Returns top_k most relevant chunks.
    """
    model      = SentenceTransformer(MODEL_NAME)
    query_vec  = model.encode([query], dtype="float32")
    distances, indices = index.search(query_vec, top_k)

    results = []
    for dist, idx in zip(distances[0], indices[0]):
        chunk = chunks[idx].copy()
        chunk["score"] = float(dist)
        results.append(chunk)

    return results