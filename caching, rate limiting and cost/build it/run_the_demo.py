"""Run an offline demonstration of caching and cost controls."""

from caching_cost import (
    CostTracker,
    ExactCache,
    MODEL_PRICING,
    SemanticCache,
    TokenBucketRateLimiter,
    calculate_cost,
    route_model,
)


def simulate_llm_call(model, query):
    input_tokens = len(query.split()) * 4 + 500
    output_tokens = 150 + len(query.split()) * 2
    return {
        "model": model,
        "response": f"[Simulated {model} response to: {query[:50]}...]",
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "latency_ms": 200 + output_tokens * 2,
    }


def run_demo():
    print("=" * 65)
    print("  Caching, Rate Limiting & Cost Optimization")
    print("=" * 65)

    print("\n--- Cost Calculator (illustrative rates) ---")
    for model in list(MODEL_PRICING)[:6]:
        estimate = calculate_cost(model, 1000, 500)
        print(f"  {model}: ${estimate['total_cost']:.6f} per 1K input + 500 output")

    print("\n--- Cached Input Discount ---")
    uncached = calculate_cost("claude-sonnet-4", 2000, 500)
    cached = calculate_cost("claude-sonnet-4", 2000, 500, cached_input_tokens=1500)
    print(f"  Without provider cache: ${uncached['total_cost']:.6f}")
    print(f"  With 1,500 cached tokens: ${cached['total_cost']:.6f}")

    print("\n--- Exact Cache ---")
    exact_cache = ExactCache(max_size=100, ttl_seconds=300)
    messages = [{"role": "user", "content": "What is the return policy?"}]
    print("  First lookup:", "HIT" if exact_cache.get("gpt-4o-mini", messages) else "MISS")
    exact_cache.put("gpt-4o-mini", messages, 0.0, "Returns are accepted within 30 days.")
    print("  Second lookup:", exact_cache.get("gpt-4o-mini", messages))
    print("  Non-zero temperature:", exact_cache.get("gpt-4o-mini", messages, 0.7))
    print("  Stats:", exact_cache.stats())

    print("\n--- Semantic Cache (lexical teaching embedder) ---")
    semantic_cache = SemanticCache(similarity_threshold=0.55)
    semantic_cache.put("How do I return an item?", "Returns are accepted within 30 days.")
    semantic_hit = semantic_cache.get("How can I return this item?")
    print("  Similar-query lookup:", semantic_hit or "MISS")
    print("  Stats:", semantic_cache.stats())

    print("\n--- Token Bucket ---")
    limiter = TokenBucketRateLimiter()
    for request_number in range(1, 13):
        result = limiter.consume("demo-user", 1000, tier="free")
        status = "OK" if result["allowed"] else f"BLOCKED ({result['reason']})"
        if request_number <= 5 or not result["allowed"]:
            print(f"  Request {request_number}: {status}")
    print("  Usage:", limiter.get_usage("demo-user"))

    print("\n--- Model Routing ---")
    for query in (
        "What time do you close?",
        "Summarize this quarterly earnings report",
        "Analyze trade-offs between microservices and monoliths",
    ):
        route = route_model(query, "pro")
        print(f"  {query!r} -> {route['model']} ({route['complexity']})")

    queries = [
        "What is the return policy?",
        "How do I return something?",
        "What are your store hours?",
        "When do you open?",
        "What is the difference between TCP and UDP?",
        "Explain the difference between TCP and UDP",
        "Hello",
        "Hello",
        "What is your phone number?",
        "Write a Python function to sort a list",
        "Analyze the pros and cons of serverless architecture",
    ]
    before_tracker = CostTracker(monthly_budget=1000)
    after_tracker = CostTracker(monthly_budget=1000)
    exact_cache = ExactCache()
    semantic_cache = SemanticCache(similarity_threshold=0.65)

    for query in queries:
        before = simulate_llm_call("gpt-4o", query)
        before_tracker.log_call(
            "gpt-4o",
            before["input_tokens"],
            before["output_tokens"],
            latency_ms=before["latency_ms"],
        )

        route = route_model(query)
        messages = [{"role": "user", "content": query}]
        exact_hit = exact_cache.get(route["model"], messages)
        semantic_hit = None if exact_hit else semantic_cache.get(query)
        if exact_hit or semantic_hit:
            hit_tokens = len(query.split()) * 4 + 500
            hit_output_tokens = 150 + len(query.split()) * 2
            after_tracker.log_call(
                route["model"],
                hit_tokens,
                hit_output_tokens,
                latency_ms=5 if exact_hit else 15,
                cache_status="hit",
            )
            continue

        result = simulate_llm_call(route["model"], query)
        after_tracker.log_call(
            route["model"],
            result["input_tokens"],
            result["output_tokens"],
            latency_ms=result["latency_ms"],
        )
        exact_cache.put(route["model"], messages, 0.0, result["response"])
        semantic_cache.put(query, result["response"])

    before_summary = before_tracker.summary()
    after_summary = after_tracker.summary()
    savings = (
        1 - after_summary["total_cost"] / before_summary["total_cost"]
        if before_summary["total_cost"]
        else 0
    )
    print("\n--- Optimization Comparison ---")
    print(f"  Before: ${before_summary['total_cost']:.6f}")
    print(f"  After:  ${after_summary['total_cost']:.6f}")
    print(f"  Cost reduction: {savings:.1%}")
    print(f"  Cache hit rate: {after_summary['cache_hit_rate']:.1%}")
    print(f"  Cache savings estimate: ${after_summary['cache_savings']['saved']:.6f}")

    print("\n--- Budget Alerts ---")
    budget_tracker = CostTracker(monthly_budget=0.01)
    for _ in range(4):
        budget_tracker.log_call("gpt-4o", 1000, 0)
    for alert in budget_tracker.alerts:
        print(f"  {alert['level'].upper()}: {alert['message']}")
    print("\nDemo complete. No provider API calls were made.")


if __name__ == "__main__":
    run_demo()
