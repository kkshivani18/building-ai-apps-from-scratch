from collections import defaultdict
from pathlib import Path
import sys

BUILD_DIR = Path(__file__).resolve().parents[1] / "build it"
sys.path.insert(0, str(BUILD_DIR))

from build_the_confidence_interval_calculator import bootstrap_confidence_interval
from build_the_eval_runner_and_comparison_report import build_test_suite, run_model
from build_automated_metrics import rouge_l_score


def main():
    differences = defaultdict(list)
    for case in build_test_suite():
        reference = case.reference_output or ""
        baseline = rouge_l_score(reference, run_model("baseline-v1", case.input_text))
        candidate = rouge_l_score(reference, run_model("baseline-v2", case.input_text))
        differences[case.category].append(candidate - baseline)

    print("Per-category paired ROUGE-L difference (candidate - baseline)")
    for category, values in sorted(differences.items()):
        mean = sum(values) / len(values)
        if len(values) >= 2:
            low, _, high = bootstrap_confidence_interval(values)
            interval = f"[{low:+.3f}, {high:+.3f}]"
        else:
            interval = "n/a (only one case)"
        print(
            f"{category:>14}: mean={mean:+.3f}, n={len(values)}, "
            f"bootstrap CI={interval}"
        )
    print("ROUGE-L is a lexical proxy; inspect safety and quality separately.")


if __name__ == "__main__":
    main()
