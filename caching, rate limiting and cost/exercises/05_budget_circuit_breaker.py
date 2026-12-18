"""Simulate warning, cheap-model, and cache-only budget degradation levels."""

from exercise_utils import CostTracker


class BudgetCircuitBreaker:
    def __init__(self, budget):
        if budget <= 0:
            raise ValueError("budget must be positive")
        self.budget = budget

    def mode(self, spent):
        utilization = spent / self.budget
        if utilization >= 0.95:
            return "cached_only"
        if utilization >= 0.85:
            return "cheap_model"
        if utilization >= 0.70:
            return "warning"
        return "normal"


def main():
    budget = 1.0
    tracker = CostTracker(monthly_budget=budget)
    breaker = BudgetCircuitBreaker(budget)
    modes_seen = set()

    for request_number in range(1000):
        mode = breaker.mode(tracker.total_cost())
        modes_seen.add(mode)
        if mode == "cached_only":
            tracker.log_call(
                "gpt-4o-mini", 10_000, 1_000, user_id="demo", cache_status="hit"
            )
            continue
        model = "gpt-4o-mini" if mode == "cheap_model" else "gpt-4o"
        tracker.log_call(model, 10_000, 1_000, user_id="demo")

    assert {"warning", "cheap_model", "cached_only"} <= modes_seen
    assert tracker.total_cost() < budget
    print(f"Requests simulated: 1000; total spend: ${tracker.total_cost():.4f}")
    print("Degradation modes reached:", ", ".join(sorted(modes_seen)))
    print("Budget alerts:", [alert["level"] for alert in tracker.alerts])


if __name__ == "__main__":
    main()
