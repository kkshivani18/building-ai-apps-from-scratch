from pathlib import Path
import sys

BUILD_DIR = Path(__file__).resolve().parents[1] / "build it"
sys.path.insert(0, str(BUILD_DIR))

from build_the_eval_runner_and_comparison_report import build_test_suite


def count_eval_cases():
    return len(build_test_suite())
