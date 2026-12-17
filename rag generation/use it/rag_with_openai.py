"""Run the RAG lesson locally or connect it to OpenAI with --openai."""

import argparse
import os
from pathlib import Path
import sys

LESSON_DIR = Path(__file__).resolve().parents[1]
BUILD_DIR = LESSON_DIR / "build it"
sys.path.insert(0, str(BUILD_DIR))

from complete_rag_pipeline import RAGPipeline
from generation_simulated import simple_generate


DOCUMENTS = [
    "Standard subscriptions may request a refund within 30 days. "
    "Enterprise subscriptions have a 60-day refund window. Approved "
    "enterprise refunds are prorated based on the unused subscription period.",
    "Enterprise customers can contact their account manager to request "
    "a refund. The 60-day window starts on the subscription purchase date.",
    "Customers can cancel a subscription at any time from account settings. "
    "Cancellation stops the next renewal but does not automatically issue a refund.",
]


def answer_with_openai(question):
    if not os.environ.get("OPENAI_API_KEY"):
        raise SystemExit(
            "Set OPENAI_API_KEY before using --openai. The local demo needs no key."
        )

    try:
        from openai import OpenAI
    except ImportError as exc:
        raise SystemExit(
            "The optional OpenAI path requires the openai package. "
            "Install it with: python -m pip install openai"
        ) from exc

    from cosine_similarity_search import cosine_similarity
    from document_chunking import chunk_text
    from prompt_construction import build_rag_prompt

    chunks = []
    for source_id, document in enumerate(DOCUMENTS, start=1):
        for chunk_id, text in enumerate(chunk_text(document), start=1):
            chunks.append(
                {"source": f"document-{source_id}", "chunk": chunk_id, "text": text}
            )

    client = OpenAI()
    embedding_model = "text-embedding-3-small"
    chunk_response = client.embeddings.create(
        model=embedding_model,
        input=[chunk["text"] for chunk in chunks],
    )
    query_response = client.embeddings.create(
        model=embedding_model,
        input=[question],
    )
    query_embedding = query_response.data[0].embedding
    ranked = sorted(
        (
            (
                cosine_similarity(query_embedding, item.embedding),
                chunk,
            )
            for chunk, item in zip(chunks, chunk_response.data)
        ),
        key=lambda result: result[0],
        reverse=True,
    )[:3]

    retrieved = [
        (
            f"[{chunk['source']}, chunk {chunk['chunk']}]\n{chunk['text']}",
            score,
        )
        for score, chunk in ranked
    ]
    prompt = build_rag_prompt(question, [text for text, _ in retrieved])
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
    )

    print("OpenAI-backed RAG")
    for text, score in retrieved:
        print(f"\nRetrieved (cosine={score:.3f}):\n{text}")
    print(f"\nAnswer:\n{response.choices[0].message.content}")


def run_local_demo(question):
    pipeline = RAGPipeline()
    pipeline.index(DOCUMENTS)
    prompt, retrieved = pipeline.query(question, top_k=3)

    print("Local TF-IDF RAG demo (no API calls)")
    for text, score in retrieved:
        print(f"\nRetrieved (cosine={score:.3f}):\n{text}")
    print(f"\nPrompt:\n{prompt}")
    print(f"\nSimulated answer:\n{simple_generate(prompt, [text for text, _ in retrieved])}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--openai",
        action="store_true",
        help="Use OpenAI embeddings and generation instead of the local demo.",
    )
    parser.add_argument(
        "--question",
        default="What is the enterprise refund policy?",
        help="Question to retrieve context for.",
    )
    args = parser.parse_args()

    if args.openai:
        answer_with_openai(args.question)
    else:
        run_local_demo(args.question)


if __name__ == "__main__":
    main()
