from rag_exercise_utils import retrieve

from prompt_construction import build_rag_prompt


def main():
    query = "What refund window applies to enterprise customers?"
    results = retrieve(query, top_k=3)
    cited_chunks = [
        f"[Source: {chunk['source']}, chunk {chunk['position']}]\n{chunk['text']}"
        for _, chunk in results
    ]
    prompt = build_rag_prompt(query, cited_chunks)

    for score, chunk in results:
        print(
            f"{chunk['source']} chunk {chunk['position']} "
            f"(cosine={score:.3f})"
        )
    print("\nAttributed prompt:\n")
    print(prompt)


if __name__ == "__main__":
    main()
