from rag_exercise_utils import make_chunks, retrieve

from prompt_construction import build_rag_prompt


def main():
    history = [
        ("user", "Tell me about the enterprise refund policy."),
        ("assistant", "Enterprise subscriptions have a prorated refund policy."),
    ]
    follow_up = "What about its time window?"
    standalone_query = f"{history[0][1]} {follow_up}"
    results = retrieve(standalone_query, make_chunks(), top_k=3)
    context = [
        f"[Source: {chunk['source']}]\n{chunk['text']}" for _, chunk in results
    ]
    history_text = "\n".join(f"{role.title()}: {text}" for role, text in history)
    prompt = build_rag_prompt(
        f"{history_text}\nFollow-up question: {follow_up}", context
    )

    print(f"Follow-up: {follow_up}")
    print(f"Resolved retrieval query: {standalone_query}")
    print("Retrieved sources:", ", ".join(chunk["source"] for _, chunk in results))
    print("\nConversation-aware prompt:\n")
    print(prompt)


if __name__ == "__main__":
    main()
