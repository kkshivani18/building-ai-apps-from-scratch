from build_the_eval_runner_and_comparison_report import build_test_suite, run_model, run_eval_suite, compare_eval_runs, print_comparison_report
from build_automated_metrics import rouge_l_score
from build_llm_as_judge_scorer import score_with_llm_judge
from build_the_confidence_interval_calculator import bootstrap_confidence_interval, wilson_confidence_interval 

def run_demo():
    print("=" * 70)
    print("  Evaluation & Testing LLM Applications")
    print("=" * 70)

    test_suite = build_test_suite()
    print(f"\n--- Test Suite: {len(test_suite)} cases ---")
    for tc in test_suite:
        print(f"  [{tc.id}] {tc.category}: {tc.input_text[:60]}...")

    print(f"\n--- ROUGE-L Scores ---")
    rouge_tests = [
        ("The capital of France is Paris.", "Paris is the capital of France."),
        ("Machine learning uses data to learn patterns.", "Deep learning is a subset of AI."),
        ("Python is a programming language.", "Python is a programming language."),
    ]
    for ref, hyp in rouge_tests:
        score = rouge_l_score(ref, hyp)
        print(f"  ROUGE-L: {score:.4f}")
        print(f"    ref: {ref[:50]}")
        print(f"    hyp: {hyp[:50]}")

    print(f"\n--- LLM-as-Judge Scoring ---")
    sample_case = test_suite[1]
    sample_output = run_model("gpt-4o", sample_case.input_text)
    scores = score_with_llm_judge(
        sample_case.input_text, sample_output, sample_case.reference_output
    )
    print(f"  Input: {sample_case.input_text[:60]}...")
    print(f"  Output: {sample_output[:60]}...")
    for s in scores:
        print(f"    {s.criterion}: {s.score}/5 -- {s.reasoning[:70]}...")

    print(f"\n--- Confidence Intervals ---")
    sample_scores = [4, 5, 3, 4, 4, 5, 3, 4, 5, 4, 3, 4, 4, 5, 4]
    ci = bootstrap_confidence_interval(sample_scores)
    print(f"  Scores: {sample_scores}")
    print(f"  Bootstrap CI: [{ci[0]:.4f}, {ci[1]:.4f}, {ci[2]:.4f}]")
    print(f"  (lower bound, mean, upper bound)")

    passing = sum(1 for s in sample_scores if s >= 4)
    wilson_ci = wilson_confidence_interval(passing, len(sample_scores))
    print(f"  Pass rate (>=4): {passing}/{len(sample_scores)} = {passing/len(sample_scores):.1%}")
    print(f"  Wilson CI: [{wilson_ci[0]:.4f}, {wilson_ci[1]:.4f}]")

    print(f"\n--- Full Eval Run: baseline-v1 ---")
    baseline_results = run_eval_suite(test_suite, "baseline-v1", "v1.0")
    for r in baseline_results:
        avg = r.average_score()
        print(f"  [{r.test_case_id}] avg={avg:.2f} | {', '.join(f'{s.criterion}={s.score}' for s in r.scores)}")

    print(f"\n--- Full Eval Run: baseline-v2 ---")
    new_results = run_eval_suite(test_suite, "baseline-v2", "v2.0")
    for r in new_results:
        avg = r.average_score()
        print(f"  [{r.test_case_id}] avg={avg:.2f} | {', '.join(f'{s.criterion}={s.score}' for s in r.scores)}")

    print(f"\n--- Comparison Report ---")
    report = compare_eval_runs(baseline_results, new_results)
    print_comparison_report(report)

    print(f"\n--- Per-Category Breakdown ---")
    categories = {}
    for tc, result in zip(test_suite, new_results):
        if tc.category not in categories:
            categories[tc.category] = []
        categories[tc.category].append(result.average_score())
    for cat, cat_scores in sorted(categories.items()):
        avg = sum(cat_scores) / len(cat_scores)
        print(f"  {cat}: avg={avg:.2f} ({len(cat_scores)} cases)")

    print(f"\n--- Sample Size Analysis ---")
    for n in [50, 100, 200, 500, 1000]:
        ci = wilson_confidence_interval(int(n * 0.9), n)
        width = ci[1] - ci[0]
        print(f"  n={n:>5}: 90% accuracy -> CI [{ci[0]:.3f}, {ci[1]:.3f}] (width: {width:.3f})")


if __name__ == "__main__":
    run_demo()