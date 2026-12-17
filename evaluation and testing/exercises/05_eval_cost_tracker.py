import argparse

from eval_exercise_utils import count_eval_cases


def estimate_cost(calls, input_tokens, output_tokens, input_rate, output_rate):
    input_cost = calls * input_tokens * input_rate / 1_000_000
    output_cost = calls * output_tokens * output_rate / 1_000_000
    return input_cost + output_cost


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--criteria-per-case", type=int, default=4)
    parser.add_argument("--input-tokens", type=int, default=500)
    parser.add_argument("--output-tokens", type=int, default=100)
    parser.add_argument(
        "--input-usd-per-million",
        type=float,
        default=0.25,
        help="Illustrative input rate; replace with your provider's current rate.",
    )
    parser.add_argument(
        "--output-usd-per-million",
        type=float,
        default=2.00,
        help="Illustrative output rate; replace with your provider's current rate.",
    )
    parser.add_argument("--runs-per-week", type=int, default=10)
    args = parser.parse_args()

    cases = count_eval_cases()
    calls = cases * args.criteria_per_case
    per_run = estimate_cost(
        calls,
        args.input_tokens,
        args.output_tokens,
        args.input_usd_per_million,
        args.output_usd_per_million,
    )
    monthly = per_run * args.runs_per_week * 4.33
    print(f"Cases: {cases}; judge calls per run: {calls}")
    print(f"Estimated cost per run: ${per_run:.4f}")
    print(f"Estimated monthly cost: ${monthly:.2f}")
    print("Rates and token counts are assumptions, not measured provider usage.")


if __name__ == "__main__":
    main()
