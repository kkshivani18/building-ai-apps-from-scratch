import hashlib
import math
import sys
import time
from pathlib import Path

MODULE_DIR = Path(__file__).resolve().parent.parent / "build it"
sys.path.insert(0, str(MODULE_DIR))

from llm_caller_with_retry_and_streaming import estimate_tokens


DOCUMENTS = [
    "RAG retrieves relevant documents before generation.",
    "Semantic caching can reduce repeated LLM requests.",
    "Guardrails validate input and output text.",
    "Prompt templates support versioning and A/B tests.",
    "Exponential backoff retries transient provider failures.",
]


def embedding(text):
    digest = hashlib.sha256(text.lower().encode()).digest()
    return [byte / 255 for byte in digest[:32]]


def cosine(left, right):
    dot = sum(a * b for a, b in zip(left, right))
    return dot / (math.sqrt(sum(a * a for a in left)) * math.sqrt(sum(b * b for b in right)))


def retrieve(query, count=3):
    query_embedding = embedding(query)
    ranked = sorted(
        ((cosine(query_embedding, embedding(document)), document) for document in DOCUMENTS),
        reverse=True,
    )
    return ranked[:count]


def main():
    query = "How does retrieval augment generation?"
    started = time.perf_counter()
    context = retrieve(query)
    retrieval_ms = (time.perf_counter() - started) * 1000

    baseline = f"Answer based on general knowledge: {query}"
    augmented = "Context:\n" + "\n".join(text for _, text in context)
    augmented += f"\n\nQuestion: {query}"

    print("Query:", query)
    print("Retrieved:")
    for score, document in context:
        print(f"  {score:.4f} {document}")
    print(f"Retrieval latency: {retrieval_ms:.3f} ms")
    print("Baseline tokens:", estimate_tokens(baseline))
    print("Augmented tokens:", estimate_tokens(augmented))


if __name__ == "__main__":
    main()
