# ingestion/reranker.py
# PURPOSE: Rerank retrieved chunks for better accuracy
# Uses CrossEncoder model to score query-chunk pairs

from sentence_transformers import CrossEncoder

RERANK_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"

def rerank(query: str, chunks: list, top_k: int = 3) -> list:
    """
    Takes retrieved chunks and reranks them
    using CrossEncoder model.
    
    CrossEncoder scores each query-chunk pair
    and returns most relevant ones!
    
    Returns top_k most relevant chunks.
    """
    print(f"  Reranking {len(chunks)} chunks...")
    
    # Load reranker model
    model = CrossEncoder(RERANK_MODEL)
    
    # Create pairs of [query, chunk_content]
    pairs = [
        [query, chunk["content"][:500]] 
        for chunk in chunks
    ]
    
    # Get relevance scores
    scores = model.predict(pairs)
    
    # Add rerank score to each chunk
    for chunk, score in zip(chunks, scores):
        chunk["rerank_score"] = round(float(score), 4)
    
    # Sort by score (higher = more relevant)
    reranked = sorted(
        chunks,
        key=lambda x: x["rerank_score"],
        reverse=True
    )
    
    print(f"  Top {top_k} chunks selected after reranking!")
    
    # Return only top_k
    return reranked[:top_k]