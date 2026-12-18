"""Project monthly spend from a trailing seven-day weekday/weekend pattern."""

from calendar import monthrange
from datetime import datetime, timedelta, timezone
import argparse

from exercise_utils import CostTracker


def project_monthly_cost(logs, monthly_budget, now=None):
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    if monthly_budget <= 0:
        raise ValueError("monthly_budget must be positive")

    today = now.date()
    window_start_date = today - timedelta(days=6)
    daily_costs = {
        window_start_date + timedelta(days=offset): 0.0 for offset in range(7)
    }
    month_spend = 0.0
    for entry in logs:
        timestamp = entry["timestamp"]
        date = datetime.fromtimestamp(timestamp, timezone.utc).date()
        if (date.year, date.month) == (today.year, today.month):
            month_spend += entry["cost"]
        if window_start_date <= date <= today and timestamp <= now.timestamp():
            daily_costs[date] = daily_costs.get(date, 0.0) + entry["cost"]

    weekdays = [cost for date, cost in daily_costs.items() if date.weekday() < 5]
    weekends = [cost for date, cost in daily_costs.items() if date.weekday() >= 5]
    overall_average = sum(daily_costs.values()) / 7 if daily_costs else 0.0
    weekday_average = sum(weekdays) / len(weekdays) if weekdays else overall_average
    weekend_average = sum(weekends) / len(weekends) if weekends else overall_average

    days_in_month = monthrange(today.year, today.month)[1]
    remaining_weekdays = 0
    remaining_weekends = 0
    for day in range(today.day + 1, days_in_month + 1):
        if datetime(today.year, today.month, day).weekday() < 5:
            remaining_weekdays += 1
        else:
            remaining_weekends += 1
    projected = (
        month_spend
        + weekday_average * remaining_weekdays
        + weekend_average * remaining_weekends
    )
    return {
        "month_to_date_cost": round(month_spend, 6),
        "weekday_daily_average": round(weekday_average, 6),
        "weekend_daily_average": round(weekend_average, 6),
        "projected_monthly_cost": round(projected, 6),
        "monthly_budget": monthly_budget,
        "exceeds_budget_by_20_percent": projected > monthly_budget * 1.2,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget", type=float, default=1000.0)
    args = parser.parse_args()
    tracker = CostTracker(monthly_budget=args.budget)
    now = datetime.now(timezone.utc)
    for day_ago in range(7, 0, -1):
        sample_time = (now.timestamp() - day_ago * 24 * 60 * 60)
        tracker.log_call("gpt-4o-mini", 20_000, 2_000, user_id=f"sample-{day_ago}")
        tracker.logs[-1]["timestamp"] = sample_time
    projection = project_monthly_cost(tracker.logs, args.budget, now=now)
    for key, value in projection.items():
        print(f"{key}: {value}")
    print("Projection is a forecast from this sample window, not a provider invoice.")


if __name__ == "__main__":
    main()
