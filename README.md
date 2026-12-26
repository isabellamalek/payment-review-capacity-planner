# Payment Review Capacity Planner

**A synthetic fintech operations case study | Python · discrete-event simulation · capacity planning**

Payment operations teams need to resolve time-sensitive transaction alerts quickly without letting the standard review queue grow unchecked. This project models an illustrative manual-review workflow and compares staffing schedules and queue prioritization policies under normal and elevated demand.

## Business question

Can a risk-aware review queue and flexible staffing during peak hours achieve better service levels than fixed staffing, without unnecessarily increasing labor costs?

The example uses two illustrative service-level targets: complete 95% of urgent reviews within 30 minutes and 90% of standard reviews within 90 minutes.

## Approach

- Generate independent daily alert streams with variable hourly arrival rates. 22% of alerts are urgent; review durations follow different log-normal distributions by urgency.
- Model each alert's queueing and completion using an event-driven simulator with a nonpreemptive priority queue.
- Compare seven fixed and flexible staffing policies. Reuse identical simulated days across policies for fair comparisons.
- Run 200 simulated days per policy at normal demand and 25% higher demand. Track SLA attainment, daily tail waits, closing backlog and illustrative labor costs, including overtime.

## Results

![Payment review staffing comparison — urgent and standard SLA attainment and daily labor costs](staffing-summary.png)

At normal demand, the expanded flexible schedule (3, 3, 5, 5, 5, 4, 3, 3 reviewers by hour) balances service and cost.

| Policy | Urgent SLA | Standard SLA | Mean daily p95 wait | Daily labor cost |
|---|---:|---:|---:|---:|
| 3 reviewers, FIFO | 22.6% | 53.6% | 150.6 min | $1,137.51 |
| 3 reviewers, risk priority | 93.0% | 35.5% | 184.2 min | $1,137.40 |
| 4 reviewers, risk priority | 95.8% | 83.3% | 77.4 min | $1,146.92 |
| **Expanded flex, risk priority** | **96.3%** | **95.6%** | **51.3 min** | **$1,107.27** |
| 5 reviewers, risk priority | 96.9% | 99.9% | 28.7 min | $1,368.98 |

**Decision:** In this scenario, expanded flexible coverage is a starting point for a staffing pilot: both illustrative service-level targets are met, at about 19% lower modeled daily labor cost than five reviewers all day. Prioritizing urgent cases alone is not sufficient because it can create unacceptable standard-case delays.

At 25% higher volume, expanded flex still meets the urgent target (95.6%) but misses the standard target (62.4%). The five-reviewer policy also misses the standard target (86.4%), suggesting surge escalation or additional capacity should be tested rather than promising the same SLA at higher demand.

The complete results, including approximate 95% confidence-interval half-widths for average daily urgent-SLA attainment, are in [results.csv](results.csv).

## Implementation and reproducibility

Python 3.9+ with no external dependencies:

```bash
python3 simulation.py
python3 simulation.py --days 500 --seed 42 --output sensitivity.csv
python3 -m unittest -v
```

- [simulation.py](simulation.py): inputs, discrete-event queue, staffing assumptions, experiment and CSV export.
- [test_simulation.py](test_simulation.py): six unit tests covering reproducibility, prioritization, no preemption, overtime and metrics.
- [results.csv](results.csv): all 14 policy-and-demand combinations from the default seeded experiment.
- [make_chart.py](make_chart.py): regenerate the visual summary from the results CSV.

## Next steps for a real pilot

Validate arrival and service-time distributions with operations stakeholders, agree on fair escalation and SLA definitions, model shift constraints and breaks, and monitor per-class backlog and reviewer workload after rollout. The overtime cost model assumes payment for actual after-hours reviewer time; staffing rules and local compensation arrangements could change the cost comparison. No conclusions about fraud accuracy or financial loss are made.
