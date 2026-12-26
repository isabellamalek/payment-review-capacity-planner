import unittest

from simulation import Alert, Scenario, experiment, percentile, sample_day, simulate


class ReviewQueueTests(unittest.TestCase):
    def test_repeatable_input(self):
        self.assertEqual(sample_day(42), sample_day(42))

    def test_immediate_review(self):
        result = simulate([Alert(0, 0, True, 6)], Scenario("single", (1,) * 8, False))
        self.assertEqual(result["p95_queue_minutes"], 0)
        self.assertEqual(result["high_risk_sla_pct"], 100)

    def test_priority_does_not_preempt_active_review(self):
        alerts = [Alert(0, 0, False, 25), Alert(1, 1, False, 20), Alert(2, 2, True, 5)]
        fifo = simulate(alerts, Scenario("FIFO", (1,) * 8, False))
        priority = simulate(alerts, Scenario("priority", (1,) * 8, True))
        self.assertEqual(fifo["high_risk_sla_pct"], 0)
        self.assertEqual(priority["high_risk_sla_pct"], 100)

    def test_overtime(self):
        result = simulate([Alert(0, 475, False, 15)], Scenario("single", (1,) * 8, False))
        self.assertEqual(result["closing_backlog"], 1)
        self.assertAlmostEqual(result["daily_labor_cost"], 272 + 34 * 1.5 * 10 / 60)

    def test_percentile(self):
        self.assertEqual(percentile([0, 10], 0.95), 9.5)

    def test_experiment_reproducible(self):
        self.assertEqual(experiment(3, 15), experiment(3, 15))


if __name__ == "__main__":
    unittest.main()
