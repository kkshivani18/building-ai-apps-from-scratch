"""Classify queries by nearest labeled lexical-vector example."""

from exercise_utils import cosine_similarity, simple_embed


TRAINING_EXAMPLES = {
    "simple": [
        "What time does the store open?",
        "Where is your office address?",
        "What is the phone number?",
        "How much does shipping cost?",
        "Can I return this item?",
        "Do you have this product in stock?",
        "When do you close today?",
        "How can I reset my password?",
        "What are the store hours?",
        "Where can I find my order number?",
        "Is delivery free?",
        "How do I contact support?",
        "Can I change my shipping address?",
        "What payment methods do you accept?",
        "How long is the warranty?",
        "Hi, can you help me?",
        "Thanks for your help",
    ],
    "medium": [
        "Summarize the latest quarterly report",
        "Explain how the refund process works",
        "Describe the main features of this plan",
        "Give me an overview of the support options",
        "What does this product documentation say?",
        "Summarize these meeting notes",
        "Explain the difference between these two plans",
        "Rewrite this email in a more formal tone",
        "Extract the key dates from this document",
        "List the main causes of the outage",
        "What are the steps in the onboarding process?",
        "Compare the basic and premium subscriptions",
        "Give a short explanation of this invoice",
        "Find the important points in this policy",
        "Organize these feedback comments by topic",
        "Translate this short message into French",
        "Describe the trend in these monthly figures",
    ],
    "complex": [
        "Analyze the trade-offs between microservices and monoliths",
        "Design a fault tolerant payment processing architecture",
        "Write code for a balanced binary search tree",
        "Debug this concurrent program and explain the race condition",
        "Debug a deadlock between concurrent worker threads",
        "Debug the race condition in this asynchronous request handler",
        "Debug a concurrency failure in a distributed service",
        "Debug a deadlock in a multi-threaded service",
        "Evaluate the security and scalability of this design",
        "Compare three database architectures for this workload",
        "Derive an optimization strategy under these constraints",
        "Architect a migration plan with zero downtime",
        "Analyze the failure modes of this deployment topology",
        "Evaluate the implications of this regulatory change",
        "Refactor this service into independently deployable components",
        "Create a threat model for this multi tenant application",
    ],
}

TEST_EXAMPLES = [
    ("Where is your store located?", "simple"),
    ("How do I check an order status?", "simple"),
    ("Tell me your return policy", "simple"),
    ("Summarize the customer survey results", "medium"),
    ("Explain the steps for changing a subscription", "medium"),
    ("Extract the totals from this sales report", "medium"),
    ("Design a scalable event processing platform", "complex"),
    ("Debug this deadlock in the worker pool", "complex"),
    ("Analyze consistency trade-offs for a distributed database", "complex"),
    ("What time are you open on Sunday?", "simple"),
    ("Rewrite this product description for clarity", "medium"),
    ("Architect a secure multi region data platform", "complex"),
    ("How much is the monthly plan?", "simple"),
    ("List the key decisions in these notes", "medium"),
    ("Evaluate latency and availability trade-offs", "complex"),
    ("Can I update my billing address?", "simple"),
    ("Describe the main changes in this release", "medium"),
    ("Write code to detect cycles in a dependency graph", "complex"),
    ("What is the support email?", "simple"),
    ("Compare the findings across these documents", "medium"),
]


def classify(query):
    query_vector = simple_embed(query)
    best_label = None
    best_similarity = -1.0
    for label, examples in TRAINING_EXAMPLES.items():
        for example in examples:
            similarity = cosine_similarity(query_vector, simple_embed(example))
            if similarity > best_similarity:
                best_similarity = similarity
                best_label = label
    return best_label, best_similarity


def main():
    assert sum(map(len, TRAINING_EXAMPLES.values())) == 50
    correct = 0
    for query, expected in TEST_EXAMPLES:
        predicted, similarity = classify(query)
        correct += predicted == expected
        print(f"{predicted:8} sim={similarity:.3f} expected={expected:8} | {query}")
    accuracy = correct / len(TEST_EXAMPLES)
    print(f"Accuracy: {correct}/{len(TEST_EXAMPLES)} = {accuracy:.1%}")
    print("This lexical baseline is not a substitute for a calibrated embedding model.")


if __name__ == "__main__":
    main()
