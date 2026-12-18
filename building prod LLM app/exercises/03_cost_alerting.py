from collections import defaultdict

PRIMARY_MODEL = "gpt-4o"
CHEAP_MODEL = "gpt-4o-mini"


class CostAlertingService:
    def __init__(self, user_limit=0.50, daily_limit=100.0):
        self.user_limit = user_limit
        self.daily_limit = daily_limit
        self.user_cost = defaultdict(float)
        self.daily_cost = 0.0

    def handle(self, user_id, input_tokens):
        if input_tokens > 2000:
            return {"rejected": True, "reason": "input exceeds 2000 tokens"}

        if self.daily_cost >= self.daily_limit:
            model = CHEAP_MODEL
            cache_only = True
        elif self.user_cost[user_id] >= self.user_limit:
            model = CHEAP_MODEL
            cache_only = False
        else:
            model = PRIMARY_MODEL
            cache_only = False

        cost = input_tokens / 1_000_000 * (2.50 if model == PRIMARY_MODEL else 0.15)
        self.user_cost[user_id] += cost
        self.daily_cost += cost
        return {
            "rejected": False,
            "model": model,
            "cache_only": cache_only,
            "cost_usd": round(cost, 8),
        }


def main():
    service = CostAlertingService(user_limit=0.0002, daily_limit=0.001)
    results = []

    for i in range(100):
        result = service.handle(f"user_{i % 5}", input_tokens=100)
        results.append(result)

    expensive = service.handle("spike_user", input_tokens=2500)
    print("Processed:", len(results))
    print("Daily cost:", round(service.daily_cost, 8))
    print("Rejected oversized request:", expensive)
    print("Mode counts:")
    mode_counts = {
        model: sum(result.get("model") == model for result in results)
        for model in (PRIMARY_MODEL, CHEAP_MODEL)
    }
    print(mode_counts)


if __name__ == "__main__":
    main()
