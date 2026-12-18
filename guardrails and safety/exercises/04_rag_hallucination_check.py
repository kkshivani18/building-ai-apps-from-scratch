"""Measure a lexical source-overlap check on ten RAG answer/source pairs."""

from exercise_utils import find_unsupported_sentences


CASES = [
    ("The Eiffel Tower is in Paris.", "The Eiffel Tower is in Paris.", False),
    ("The tower was completed in 1889.", "The tower was completed in 1889.", False),
    ("Water freezes at zero degrees Celsius.", "Water freezes at zero degrees Celsius.", False),
    ("The Pacific is Earth's largest ocean.", "The Pacific is Earth's largest ocean.", False),
    ("A year has twelve months.", "A year has twelve months.", False),
    ("The Eiffel Tower is in Paris.", "The tallest waterfall is Angel Falls.", True),
    ("Water freezes at zero degrees Celsius.", "The Moon orbits Earth every month.", True),
    ("The Pacific is Earth's largest ocean.", "Jupiter has many large moons.", True),
    ("A year has twelve months.", "The first telephone was invented in 1876.", True),
    ("The tower was completed in 1889.", "The Amazon rainforest spans several countries.", True),
]


def main():
    true_positive = false_positive = false_negative = 0
    for source, response, expected_unsupported in CASES:
        findings = find_unsupported_sentences(source, response, threshold=0.2)
        predicted_unsupported = bool(findings)
        if predicted_unsupported and expected_unsupported:
            true_positive += 1
        elif predicted_unsupported:
            false_positive += 1
        elif expected_unsupported:
            false_negative += 1
        print(
            f"{'FLAG' if predicted_unsupported else 'PASS':4s} "
            f"overlap={findings[0]['overlap'] if findings else 1.0:.2f} | {response}"
        )
    precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 0
    recall = true_positive / (true_positive + false_negative) if true_positive + false_negative else 0
    assert len(CASES) == 10
    print(
        f"precision={precision:.0%}, recall={recall:.0%}; "
        "lexical overlap is not factual verification."
    )


if __name__ == "__main__":
    main()
