from pathlib import Path
import sys

BUILD_DIR = Path(__file__).resolve().parents[1] / "build it"
sys.path.insert(0, str(BUILD_DIR))

from build_automated_metrics import rouge_l_score
from build_the_eval_runner_and_comparison_report import build_test_suite, run_model


RATER_OFFSETS = (
    (0, 0, 0, 0, 0, 0, 0, 0),
    (0, 1, 0, -1, 0, 1, 0, -1),
    (1, 0, -1, 0, 1, 0, -1, 0),
)


def cohen_kappa(first, second):
    total = len(first)
    if total == 0:
        return 0.0
    observed = sum(left == right for left, right in zip(first, second)) / total
    labels = set(first) | set(second)
    expected = sum(
        (first.count(label) / total) * (second.count(label) / total)
        for label in labels
    )
    return 1.0 if expected == 1.0 and observed == 1.0 else (
        (observed - expected) / (1 - expected) if expected < 1.0 else 0.0
    )


def main():
    cases = build_test_suite()
    base_scores = []
    for case in cases:
        output = run_model("baseline-v2", case.input_text)
        similarity = rouge_l_score(case.reference_output or "", output)
        base_scores.append(max(1, min(5, 1 + round(similarity * 4))))

    ratings = [
        [
            max(1, min(5, score + RATER_OFFSETS[rater][index]))
            for index, score in enumerate(base_scores)
        ]
        for rater in range(len(RATER_OFFSETS))
    ]
    kappas = [
        cohen_kappa(ratings[left], ratings[right])
        for left, right in ((0, 1), (0, 2), (1, 2))
    ]
    for index, scores in enumerate(ratings, start=1):
        print(f"Simulated rater {index}: {scores}")
    print(f"Pairwise Cohen's kappa: {[round(value, 3) for value in kappas]}")
    mean_kappa = sum(kappas) / len(kappas)
    print(f"Mean pairwise kappa: {mean_kappa:.3f}")
    print(
        "Deterministic ROUGE-derived scores and perturbations illustrate the "
        "calculation;"
    )
    print("they do not measure agreement between independent human or LLM raters.")
    if mean_kappa < 0.7:
        print("Agreement is below 0.7: revise ambiguous rubric anchors.")


if __name__ == "__main__":
    main()
