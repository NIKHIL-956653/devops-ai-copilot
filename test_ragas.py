# test_ragas.py
# PURPOSE: Evaluate RAG system quality using RAGAS
from datasets import Dataset
from ragas import evaluate
import sys
sys.path.insert(0, ".")

from ragas import evaluate
from ragas.metrics import (
    faithfulness,
    answer_relevancy,
    context_precision,
    context_recall,
)
from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import LangchainEmbeddingsWrapper
from langchain_ollama import ChatOllama
from langchain_ollama import OllamaEmbeddings
from ingestion.retriever import load_vector_store, retrieve_and_rerank
from phase3_query import ask

def main():
    print("=" * 60)
    print("  DevOps AI Copilot — RAGAS Evaluation")
    print("=" * 60)

    # Load vector store
    print("\n  Loading vector store...")
    index, chunks = load_vector_store(
        index_path="vector_store/index.faiss",
        chunks_path="vector_store/chunks.pkl"
    )
    print(f"  Loaded {len(chunks)} chunks.\n")

    # Test questions with ground truth answers
    test_data = [
        {
            "question": "Which stage builds the Docker image?",
            "ground_truth": "Docker Build stage builds the Docker image"
        },
        {
            "question": "Which projects deploy to Kubernetes?",
            "ground_truth": "DevOps-Project-07 deploys to Kubernetes"
        },
        {
            "question": "Which projects use Trivy scanning?",
            "ground_truth": "wanderlust-3tier-project uses Trivy scanning"
        },
        {
            "question": "Which projects use SonarQube?",
            "ground_truth": "wanderlust-3tier-project uses SonarQube analysis"
        },
    ]

    # Collect results
    questions        = []
    answers          = []
    contexts         = []
    ground_truths    = []

    for item in test_data:
        question     = item["question"]
        ground_truth = item["ground_truth"]

        print(f"  Testing: {question}")

        # Get answer
        answer = ask(question, index, chunks)

        # Get context chunks
        retrieved = retrieve_and_rerank(
            question, index, chunks, top_k=3
        )
        context = [c["content"][:500] for c in retrieved]

        questions.append(question)
        answers.append(answer)
        contexts.append(context)
        ground_truths.append(ground_truth)

    # Create dataset
    dataset = Dataset.from_dict({
        "question":     questions,
        "answer":       answers,
        "contexts":     contexts,
        "ground_truth": ground_truths,
    })

    # Setup Ollama for RAGAS
    ollama_llm = LangchainLLMWrapper(
        ChatOllama(
            model="qwen2.5:7b",
            timeout=600,
            num_predict=512,
        )
    )
    ollama_embeddings = LangchainEmbeddingsWrapper(
        OllamaEmbeddings(model="qwen2.5:7b")
    )

    # Run RAGAS evaluation
    import ragas
    ragas.utils.RAGAS_RAISE_EXCEPTIONS = False
    print("\n  Running RAGAS evaluation...")
    results = evaluate(
        dataset,
        metrics=[
            faithfulness,
            answer_relevancy,
            context_precision,
            context_recall,
        ],
        llm=ollama_llm,
        embeddings=ollama_embeddings,
    )

    # Print results
    print("\n" + "=" * 60)
    print("  RAGAS Scores:")
    print("=" * 60)
    print(f"  Faithfulness      : {results['faithfulness'][0]:.3f}")
    print(f"  Answer Relevancy  : {results['answer_relevancy'][0]:.3f}")
    print(f"  Context Precision : {results['context_precision'][0]:.3f}")
    print(f"  Context Recall    : {results['context_recall'][0]:.3f}")
    print("=" * 60)

    # Overall verdict
    avg = sum([
        results['faithfulness'][0],
        results['answer_relevancy'][0],
        results['context_precision'][0],
        results['context_recall'][0]
    ]) / 4
    

    print(f"\n  Overall Score: {avg:.3f}")

    if avg >= 0.9:
        print("  Rating: EXCELLENT! 🔥")
    elif avg >= 0.7:
        print("  Rating: GOOD ✅")
    elif avg >= 0.5:
        print("  Rating: AVERAGE ⚠️")
    else:
        print("  Rating: NEEDS IMPROVEMENT ❌")

if __name__ == "__main__":
    main()
