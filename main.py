import sys
sys.path.insert(0, ".")

from ingestion.file_loader import load_files
from ingestion.chunker     import chunk_all
from ingestion.embedder    import build_vector_store
from collections import Counter

DATA_DIR = "data"

def main():
    print("=" * 55)
    print("  DevOps AI Copilot - Phase 1+2: Ingest + Embed")
    print("=" * 55)

    # Phase 1
    files = load_files(DATA_DIR)
    print(f"\n  Files loaded: {len(files)}")

    chunks = chunk_all(files)
    print(f"  Chunks produced: {len(chunks)}")
    for ctype, n in Counter(c["type"] for c in chunks).items():
        print(f"    {ctype:15s} -> {n}")

    # Phase 2
    print("\n  Building vector store...")
    build_vector_store(chunks)

    print("\n  [Phase 2 complete] Vector store ready!\n")

if __name__ == "__main__":
    main()