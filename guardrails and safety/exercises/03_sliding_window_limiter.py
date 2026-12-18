"""Exercise a per-user sliding-window limit with a burst of 15 requests."""

from exercise_utils import SlidingWindowRateLimiter


def main():
    now = [0.0]
    limiter = SlidingWindowRateLimiter(
        max_requests=10,
        window_seconds=60,
        clock=lambda: now[0],
    )
    results = []
    for request_number in range(15):
        now[0] = request_number * 2
        result = limiter.check_and_record("demo-user")
        results.append(result)
        if not result["allowed"]:
            print(
                f"Request {request_number + 1}: blocked; "
                f"Retry-After: {result['retry_after_seconds']} seconds"
            )
    allowed = sum(bool(result["allowed"]) for result in results)
    blocked = len(results) - allowed
    assert allowed == 10 and blocked == 5

    now[0] = 60
    recovered = limiter.check_and_record("demo-user")
    assert recovered["allowed"]
    print(f"At 2-second intervals: allowed={allowed}, blocked={blocked}")
    print("A request is admitted again after the oldest timestamp leaves the window.")


if __name__ == "__main__":
    main()
