import math
import random
import re


TOKEN_PATTERN = re.compile(r"\b\w+\b")
DIMENSIONS = 50


def tokens(text):
    return TOKEN_PATTERN.findall(text.lower())


def build_embeddings(words, seed=7):
    generator = random.Random(seed)
    return {
        word: [generator.gauss(0, 1) for _ in range(DIMENSIONS)]
        for word in sorted(words)
    }


def cosine_similarity(left, right):
    dot = sum(a * b for a, b in zip(left, right))
    norm_left = math.sqrt(sum(value * value for value in left))
    norm_right = math.sqrt(sum(value * value for value in right))
    if norm_left == 0 or norm_right == 0:
        return 0.0
    return dot / (norm_left * norm_right)


def bertscore_simulation(reference, hypothesis, embeddings):
    reference_tokens = tokens(reference)
    hypothesis_tokens = tokens(hypothesis)
    if not reference_tokens or not hypothesis_tokens:
        return 0.0, 0.0, 0.0

    precision = sum(
        max(cosine_similarity(embeddings[word], embeddings[ref_word])
            for ref_word in reference_tokens)
        for word in hypothesis_tokens
    ) / len(hypothesis_tokens)
    recall = sum(
        max(cosine_similarity(embeddings[word], embeddings[hyp_word])
            for hyp_word in hypothesis_tokens)
        for word in reference_tokens
    ) / len(reference_tokens)
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return precision, recall, f1


def main():
    examples = [
        (
            "The capital of France is Paris.",
            "Paris is the capital of France.",
        ),
        (
            "A fast car traveled down the road.",
            "A quick automobile drove along the street.",
        ),
    ]
    vocabulary = {word for pair in examples for text in pair for word in tokens(text)}
    embeddings = build_embeddings(vocabulary)

    print("Random-vector BERTScore simulation (50 dimensions; seed=7)")
    for reference, hypothesis in examples:
        precision, recall, f1 = bertscore_simulation(
            reference, hypothesis, embeddings
        )
        print(
            f"P={precision:.3f} R={recall:.3f} F1={f1:.3f} | "
            f"reference={reference!r}"
        )
        print(f"  hypothesis={hypothesis!r}")
    print("This toy metric is not a pretrained BERTScore implementation.")


if __name__ == "__main__":
    main()
