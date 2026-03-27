import sys
sys.path.insert(0, ".")

from ingestion.file_loader import load_files
from ingestion.chunker     import chunk_all
from ingestion.embedder    import build_vector_store
from collections import Counter

DEVOPS_DIR = "data/devops"
MLOPS_DIR  = "data/mlops"

def main():
    print("=" * 55)
    print("  DevOps + MLOps AI Copilot")
    print("=" * 55)

    # DevOps
    print("\n  Loading DevOps files...")
    devops_files  = load_files(DEVOPS_DIR)
    devops_chunks = chunk_all(devops_files)
    print(f"  DevOps chunks: {len(devops_chunks)}")
    build_vector_store(
        devops_chunks,
        index_path="vector_store/devops/index.faiss",
        chunks_path="vector_store/devops/chunks.pkl"
    )

    # MLOps
    print("\n  Loading MLOps files...")
    mlops_files  = load_files(MLOPS_DIR)
    mlops_chunks = chunk_all(mlops_files)
    print(f"  MLOps chunks: {len(mlops_chunks)}")
    build_vector_store(
        mlops_chunks,
        index_path="vector_store/mlops/index.faiss",
        chunks_path="vector_store/mlops/chunks.pkl"
    )

    print("\n  [Complete] Both stores ready!\n")

if __name__ == "__main__":
    main()