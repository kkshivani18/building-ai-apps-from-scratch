from pathlib import Path
import sys

BUILD_DIR = Path(__file__).resolve().parents[1] / "build it"
sys.path.insert(0, str(BUILD_DIR))

from build_the_confidence_interval_calculator import wilson_confidence_interval
from build_the_eval_runner_and_comparison_report import build_test_suite, run_model
from build_automated_metrics import rouge_l_score


def compare_outputs(reference, left, right):
    left_score = rouge_l_score(reference, left)
    right_score = rouge_l_score(reference, right)
    if left_score > right_score:
        return "baseline-v1", left_score, right_score
    if right_score > left_score:
        return "baseline-v2", left_score, right_score
    return "tie", left_score, right_score


def main():
    cases = build_test_suite()
    wins = 0
    decisive = 0
    for case in cases:
        left = run_model("baseline-v1", case.input_text)
        right = run_model("baseline-v2", case.input_text)
        winner, left_score, right_score = compare_outputs(
            case.reference_output or "", left, right
        )
        if winner != "tie":
            decisive += 1
            wins += int(winner == "baseline-v2")
        print(
            f"{case.category:>14}: {winner:>11} | "
            f"ROUGE-L {left_score:.3f} vs {right_score:.3f}"
        )

    if decisive:
        interval = wilson_confidence_interval(wins, decisive)
        print(
            f"\nbaseline-v2 decisive win rate: {wins}/{decisive} "
            f"({wins / decisive:.1%})"
        )
        print(f"95% Wilson interval: [{interval[0]:.3f}, {interval[1]:.3f}]")
    else:
        print("\nAll comparisons tied; no decisive win rate to estimate.")
    print("Pairwise preference here is a ROUGE-L proxy, not an LLM judge.")


if __name__ == "__main__":
    main()
