"""Synthetic card-payment alert queue: compare staffing and dispatch policies.

All inputs are illustrative, not production fraud or customer data.
Requires Python 3.9+; standard library only.
"""
import argparse
import csv
import heapq
import math
import random
import statistics
from dataclasses import dataclass
from pathlib import Path

SHIFT = 480  # minutes
HOURLY_ALERTS = (13, 17, 29, 37, 33, 25, 19, 12)
HIGH_RISK_TARGET = 30  # minutes from alert arrival to completed review
STANDARD_TARGET = 90
HOURLY_REVIEWER_COST = 34
OVERTIME_RATE = 1.5


@dataclass(frozen=True)
class Alert:
    id: int
    minute: float
    high_risk: bool
    review_minutes: float


@dataclass(frozen=True)
class Scenario:
    name: str
    coverage: tuple
    prioritize_risk: bool


SCENARIOS = (
    Scenario("2 reviewers / FIFO", (2,) * 8, False),
    Scenario("3 reviewers / FIFO", (3,) * 8, False),
    Scenario("3 reviewers / risk priority", (3,) * 8, True),
    Scenario("Peak flex / risk priority", (2, 2, 4, 4, 4, 3, 2, 2), True),
    Scenario("4 reviewers / risk priority", (4,) * 8, True),
    Scenario("Expanded flex / risk priority", (3, 3, 5, 5, 5, 4, 3, 3), True),
    Scenario("5 reviewers / risk priority", (5,) * 8, True),
)


def sample_day(seed, volume=1.0):
    """Generate a new synthetic day's manual-review alerts using hourly rates."""
    rng = random.Random(seed)
    alerts = []
    for hour, rate in enumerate(HOURLY_ALERTS):
        t = hour * 60
        while True:
            t += rng.expovariate(rate * volume / 60)
            if t >= (hour + 1) * 60:
                break
            high = rng.random() < 0.22
            # High-risk cases require more evidence and take longer to review.
            median = 12 if high else 7
            duration = min(45, max(2, rng.lognormvariate(math.log(median), 0.48)))
            alerts.append(Alert(len(alerts), t, high, duration))
    return alerts


def percentile(values, q):
    """Linear-interpolated sample percentile."""
    values = sorted(values)
    if not values:
        return 0.0
    x = (len(values) - 1) * q
    lo, hi = math.floor(x), math.ceil(x)
    return values[lo] + (values[hi] - values[lo]) * (x - lo)


def simulate(alerts, scenario):
    """Nonpreemptive discrete-event queue with scheduled review capacity.

    A risk-priority queue prioritizes urgent alerts, FIFO within each class.
    A staffing decrease does not interrupt reviews already in progress.
    Remaining work is completed using end-of-day staffing, with overtime billed
    for actual reviewer-minutes after closing.
    """
    events = []
    waiting = []
    running = 0
    capacity = scenario.coverage[0]
    results = []
    overtime = 0.0
    serial = 0
    for alert in alerts:
        # Priority at equal times: completion, shift update, arrival.
        heapq.heappush(events, (alert.minute, 2, serial, alert))
        serial += 1
    for hour, count in enumerate(scenario.coverage[1:], start=1):
        heapq.heappush(events, (hour * 60, 1, serial, count))
        serial += 1

    while events:
        now = events[0][0]
        while events and events[0][0] == now:
            _, kind, _, item = heapq.heappop(events)
            if kind == 0:
                running -= 1
                alert, start = item
                results.append((alert, start, now))
                overtime += max(0.0, now - max(start, SHIFT))
            elif kind == 1:
                capacity = item
            else:
                priority = 0 if scenario.prioritize_risk and item.high_risk else 1
                heapq.heappush(waiting, (priority, item.minute, item.id, item))

        while running < capacity and waiting:
            _, _, _, alert = heapq.heappop(waiting)
            running += 1
            heapq.heappush(events, (now + alert.review_minutes, 0, serial, (alert, now)))
            serial += 1

    assert len(results) == len(alerts), "Every generated alert must complete."
    assert all(a.minute <= start <= finish for a, start, finish in results)

    high = [finish - a.minute for a, _, finish in results if a.high_risk]
    standard = [finish - a.minute for a, _, finish in results if not a.high_risk]
    waits = [start - a.minute for a, start, _ in results]
    backlogged = sum(finish > SHIFT for _, _, finish in results)
    cost = HOURLY_REVIEWER_COST * (sum(scenario.coverage) + OVERTIME_RATE * overtime / 60)
    return {
        "alerts": len(alerts),
        "high_risk_sla_pct": 100 * sum(t <= HIGH_RISK_TARGET for t in high) / len(high) if high else 100.0,
        "standard_sla_pct": 100 * sum(t <= STANDARD_TARGET for t in standard) / len(standard) if standard else 100.0,
        "p95_queue_minutes": percentile(waits, .95),
        "closing_backlog": backlogged,
        "daily_labor_cost": cost,
    }


def summarize(scenario, daily_results, volume):
    mean = lambda k: statistics.mean(row[k] for row in daily_results)
    sd = statistics.stdev(row["high_risk_sla_pct"] for row in daily_results) if len(daily_results) > 1 else 0.0
    return {
        "scenario": scenario.name,
        "demand_multiplier": volume,
        "simulated_days": len(daily_results),
        "avg_daily_alerts": round(mean("alerts"), 1),
        "avg_high_risk_sla_pct": round(mean("high_risk_sla_pct"), 1),
        "high_risk_sla_ci95_halfwidth_pp": round(1.96 * sd / math.sqrt(len(daily_results)), 1),
        "avg_standard_sla_pct": round(mean("standard_sla_pct"), 1),
        "avg_daily_p95_queue_min": round(mean("p95_queue_minutes"), 1),
        "avg_closing_backlog": round(mean("closing_backlog"), 1),
        "avg_daily_labor_cost_usd": round(mean("daily_labor_cost"), 2),
    }


def experiment(days=200, seed=6103, volumes=(1.0, 1.25)):
    if days < 2:
        raise ValueError("Use at least two independent simulated days.")
    rows = []
    for volume in volumes:
        # Identical alerts and review durations across all scenarios on each day
        # make the staffing-policy comparisons paired rather than confounded.
        samples = [sample_day(seed + d, volume) for d in range(days)]
        for scenario in SCENARIOS:
            rows.append(summarize(scenario, [simulate(day, scenario) for day in samples], volume))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=200)
    parser.add_argument("--seed", type=int, default=6103)
    parser.add_argument("--output", type=Path, default=Path("results.csv"))
    args = parser.parse_args()
    rows = experiment(args.days, args.seed)
    with args.output.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print(f'{row["demand_multiplier"]:.2f}x | {row["scenario"]:<30} | urgent SLA {row["avg_high_risk_sla_pct"]:5.1f}% | standard SLA {row["avg_standard_sla_pct"]:5.1f}% | $ {row["avg_daily_labor_cost_usd"]:7.2f}/day')


if __name__ == "__main__":
    main()
