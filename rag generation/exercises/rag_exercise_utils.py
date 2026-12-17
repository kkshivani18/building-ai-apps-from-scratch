"""Shared deterministic data and helpers for the RAG exercises."""

from pathlib import Path
import re
import sys

LESSON_DIR = Path(__file__).resolve().parents[1]
BUILD_DIR = LESSON_DIR / "build it"
sys.path.insert(0, str(BUILD_DIR))

from TF_IDF_embeddings import build_vocabulary, compute_idf, tfidf_embed
from cosine_similarity_search import cosine_similarity
from document_chunking import chunk_text


DOCUMENTS = [
    {
        "id": "refund-policy",
        "text": (
            "Standard subscriptions may request a refund within 30 days. "
            "Enterprise subscriptions have a 60 days refund window. Approved "
            "enterprise refunds are prorated based on the unused subscription period."
        ),
    },
    {
        "id": "enterprise-billing",
        "text": (
            "Enterprise customers can contact their account manager to request "
            "a refund. The 60 days window starts on the subscription purchase date."
        ),
    },
    {
        "id": "cancellation",
        "text": (
            "Customers can cancel a subscription at any time from account settings. "
            "Cancellation stops the next renewal but does not automatically issue a refund."
        ),
    },
    {
        "id": "support",
        "text": (
            "Support requests receive an initial response within one business day. "
            "Enterprise customers can request priority support through their account manager."
        ),
    },
    {
        "id": "onboarding",
        "text": (
            "New customers receive an onboarding email and a kickoff call. "
            "The kickoff call covers account setup, data import, and team training."
        ),
    },
]

QUESTIONS = [
    ("What refund window applies to enterprise customers?", "refund-policy"),
    ("How is an approved enterprise refund calculated?", "refund-policy"),
    ("How can I cancel my subscription?", "cancellation"),
    ("When does support respond to a request?", "support"),
    ("What happens during customer onboarding?", "onboarding"),
]


def make_chunks(chunk_size=200, overlap=50):
    """Return chunk records that retain their source and position."""
    records = []
    for document in DOCUMENTS:
        for position, text in enumerate(
            chunk_text(document["text"], chunk_size, overlap), start=1
        ):
            records.append(
                {"source": document["id"], "position": position, "text": text}
            )
    return records


def embed_chunks(chunks, text, method="tfidf"):
    """Embed text in the vocabulary established by the supplied chunks."""
    normalize = lambda value: " ".join(re.findall(r"\b\w+\b", value.lower()))
    normalized_chunks = [normalize(chunk["text"]) for chunk in chunks]
    normalized_text = normalize(text)
    vocabulary = build_vocabulary(normalized_chunks)
    if method == "tfidf":
        idf = compute_idf(normalized_chunks, vocabulary)
        embed = lambda value: tfidf_embed(normalize(value), vocabulary, idf)
    elif method == "binary":
        embed = lambda value: [
            int(word in normalize(value).split()) for word in vocabulary
        ]
    else:
        raise ValueError(f"Unknown embedding method: {method}")
    return [embed(chunk["text"]) for chunk in chunks], embed(normalized_text)


def retrieve(query, chunks=None, top_k=3, method="tfidf"):
    """Return (score, chunk) pairs ranked by cosine similarity."""
    chunks = make_chunks() if chunks is None else chunks
    document_vectors, query_vector = embed_chunks(chunks, query, method)
    ranked = [
        (cosine_similarity(query_vector, vector), chunk)
        for chunk, vector in zip(chunks, document_vectors)
    ]
    return sorted(ranked, key=lambda result: result[0], reverse=True)[:top_k]


def relevant_source_found(query, expected_source, chunks=None, top_k=3, method="tfidf"):
    return any(
        chunk["source"] == expected_source
        for _, chunk in retrieve(query, chunks, top_k, method)
    )
