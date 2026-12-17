from rag_exercise_utils import QUESTIONS, make_chunks, retrieve


EXPECTED_EVIDENCE = {
    "What refund window applies to enterprise customers?": "60 days",
    "How is an approved enterprise refund calculated?": "prorated",
    "How can I cancel my subscription?": "account settings",
    "When does support respond to a request?": "one business day",
    "What happens during customer onboarding?": "kickoff call",
}


def main():
    chunks = make_chunks()
    hits = 0
    for question, _ in QUESTIONS:
        evidence = EXPECTED_EVIDENCE[question]
        found = any(
            evidence in chunk["text"].lower()
            for _, chunk in retrieve(question, chunks, top_k=3)
        )
        hits += int(found)
        print(f"{'HIT' if found else 'MISS'}: {question} -> {evidence}")
    print(f"\nRetrieval recall@3: {hits}/{len(QUESTIONS)} = {hits / len(QUESTIONS):.0%}")


if __name__ == "__main__":
    main()
