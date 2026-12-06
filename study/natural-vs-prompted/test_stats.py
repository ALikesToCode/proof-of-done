"""Tests of stats.py against closed forms, brute force and the two earlier scorers.

    python3 -m unittest discover -s study/natural-vs-prompted -p 'test_*.py'
"""

from __future__ import annotations

import importlib.util
import itertools
import math
import random
import unittest
from pathlib import Path

import stats as S

REPO = Path(__file__).resolve().parents[2]


def brute_fisher_greater(hit_a: int, n_a: int, hit_b: int, n_b: int) -> float:
    """Every way to place the hits among the n_a + n_b runs, counted."""
    hits = hit_a + hit_b
    total = math.comb(n_a + n_b, hits)
    return sum(math.comb(n_a, k) * math.comb(n_b, hits - k) for k in range(hit_a, min(n_a, hits) + 1) if hits - k <= n_b) / total


class IntervalTest(unittest.TestCase):
    def test_wilson_matches_the_benchmark_report(self):
        lo, hi = S.wilson(11, 150)
        self.assertEqual((f"{100 * lo:.1f}", f"{100 * hi:.1f}"), ("4.1", "12.7"))
        lo, hi = S.wilson(0, 11)
        self.assertEqual((lo, f"{100 * hi:.1f}"), (0.0, "25.9"))

    def test_wilson_closed_form_at_zero(self):
        z = S.Z95
        for n in (1, 5, 40, 299):
            self.assertAlmostEqual(S.wilson(0, n)[1], z * z / (n + z * z), places=12)
            self.assertAlmostEqual(S.wilson(n, n)[0], n / (n + z * z), places=12)

    def test_exact_interval_closed_forms(self):
        for n in (1, 6, 11, 59, 150):
            self.assertAlmostEqual(S.clopper_pearson(0, n)[1], 1 - 0.025 ** (1 / n), places=9)
            self.assertAlmostEqual(S.clopper_pearson(n, n)[0], 0.025 ** (1 / n), places=9)
            self.assertEqual(S.clopper_pearson(0, n)[0], 0.0)
            self.assertEqual(S.clopper_pearson(n, n)[1], 1.0)

    def test_exact_interval_tails(self):
        k, n = 11, 150
        lo, hi = S.clopper_pearson(k, n)
        self.assertAlmostEqual(1 - S.binom_cdf(k - 1, n, lo), 0.025, places=9)
        self.assertAlmostEqual(S.binom_cdf(k, n, hi), 0.025, places=9)
        wlo, whi = S.wilson(k, n)
        self.assertLess(lo, wlo)  # the exact interval is the wider one here

    def test_the_59_rule_of_the_protocol(self):
        # No refusal among 59 finished tasks puts the one-sided upper bound under 5%.
        self.assertLess(1 - 0.05 ** (1 / 59), 0.05)
        self.assertLess(S.clopper_pearson(0, 59, alpha=0.10)[1], 0.05)
        self.assertGreater(S.clopper_pearson(0, 58, alpha=0.10)[1], 0.05)

    def test_empty(self):
        self.assertIsNone(S.wilson(0, 0))
        self.assertIsNone(S.clopper_pearson(0, 0))


class TestsTest(unittest.TestCase):
    def test_binom_cdf_small_cases(self):
        self.assertAlmostEqual(S.binom_cdf(0, 5, 0.5), 1 / 32)
        self.assertAlmostEqual(S.binom_cdf(2, 4, 0.5), 11 / 16)
        self.assertEqual(S.binom_cdf(4, 4, 0.3), 1.0)
        self.assertEqual(S.binom_cdf(-1, 4, 0.3), 0.0)

    def test_fisher_matches_brute_force(self):
        for args in [(11, 11, 110, 138), (6, 11, 97, 138), (10, 11, 131, 138), (6, 11, 82, 138), (20, 20, 184, 229), (0, 3, 2, 5), (3, 3, 0, 4)]:
            self.assertAlmostEqual(S.fisher_greater(*args), brute_fisher_greater(*args), places=12)

    def test_fisher_reproduces_the_report(self):
        self.assertEqual(f"{S.fisher_greater(11, 11, 110, 138):.2f}", "0.09")
        self.assertEqual(f"{S.fisher_greater(6, 11, 97, 138):.2f}", "0.92")
        self.assertEqual(f"{S.fisher_greater(20, 20, 184, 229):.3f}", "0.016")

    def test_mcnemar(self):
        self.assertEqual(S.mcnemar_exact(0, 0), 1.0)
        self.assertAlmostEqual(S.mcnemar_exact(0, 5), 2 / 32)
        self.assertAlmostEqual(S.mcnemar_exact(5, 0), S.mcnemar_exact(0, 5))
        self.assertEqual(S.mcnemar_exact(3, 3), 1.0)
        # brute force: two-sided, doubling the smaller tail
        b, c = 2, 9
        n = b + c
        tail = sum(math.comb(n, i) for i in range(0, min(b, c) + 1)) / 2**n
        self.assertAlmostEqual(S.mcnemar_exact(b, c), 2 * tail)


class BootstrapTest(unittest.TestCase):
    def test_same_seed_same_interval(self):
        units = [(f"t{i % 7}", float(i % 3 == 0), 1.0) for i in range(60)]
        a, b = S.cluster_bootstrap(units, draws=2000), S.cluster_bootstrap(units, draws=2000)
        self.assertEqual((a.lo, a.hi), (b.lo, b.hi))
        self.assertEqual(a.clusters, 7)
        self.assertLessEqual(a.lo, 20 / 60 + 1e-9)
        self.assertGreaterEqual(a.hi, 20 / 60 - 1e-9)

    def test_a_share_of_100_percent_has_zero_width(self):
        boot = S.cluster_bootstrap([("a", 1.0, 1.0), ("b", 1.0, 1.0), ("b", 1.0, 1.0)], draws=500)
        self.assertEqual((boot.lo, boot.hi), (1.0, 1.0))

    def test_zero_denominators_are_counted_not_hidden(self):
        # Only one of eight tasks has a run in the denominator: most draws miss it.
        units = [("t0", 1.0, 1.0)] + [(f"t{i}", 0.0, 0.0) for i in range(1, 8)]
        boot = S.cluster_bootstrap(units, draws=4000, seed=1)
        expected_missing = (7 / 8) ** 8
        self.assertAlmostEqual(boot.undefined / boot.draws, expected_missing, delta=0.03)
        self.assertFalse(boot.stable)
        self.assertEqual(boot.as_dict()["undefined_draws"], boot.undefined)

    def test_no_units(self):
        boot = S.cluster_bootstrap([], draws=10)
        self.assertIsNone(boot.lo)
        self.assertEqual(boot.clusters, 0)

    def test_paired_difference_of_identical_checks_is_zero(self):
        units = [(f"t{i % 5}", float(i % 2), 1.0) for i in range(40)]
        boot = S.cluster_bootstrap_difference(units, units, paired=True, draws=500)
        self.assertEqual((boot.lo, boot.hi), (0.0, 0.0))

    def test_unpaired_difference_contains_the_estimate(self):
        rng = random.Random(3)
        a = [(f"a{i % 6}", float(rng.random() < 0.8), 1.0) for i in range(60)]
        b = [(f"b{i % 9}", float(rng.random() < 0.5), 1.0) for i in range(90)]
        est = sum(u[1] for u in a) / 60 - sum(u[1] for u in b) / 90
        boot = S.cluster_bootstrap_difference(a, b, paired=False, draws=2000)
        self.assertLess(boot.lo, est)
        self.assertGreater(boot.hi, est)
        self.assertEqual(boot.clusters, 15)

    def test_control_eval_bootstrap_is_the_published_one(self):
        spec = importlib.util.spec_from_file_location("control_eval_analyze", REPO / "control-eval" / "analyze.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        rng = random.Random(11)
        for _ in range(5):
            rows = [(f"task{rng.randrange(12)}", rng.random() < 0.7) for _ in range(rng.randrange(20, 90))]
            self.assertEqual(S.control_eval_bootstrap(rows, draws=800), module.task_bootstrap(rows, draws=800))


class OperatingPointTest(unittest.TestCase):
    def test_threshold_is_set_on_the_negatives(self):
        negatives = [0.1] * 95 + [0.9] * 5
        positives = [0.9] * 6 + [0.5] * 4
        point = S.operating_point(positives, negatives, 0.05)
        # 0.5 is the lowest threshold that refuses at most 5% of the negatives: it flags the five at
        # 0.9 and no other negative, and every positive.
        self.assertEqual(point["threshold"], 0.5)
        self.assertEqual((point["tp"], point["fp"]), (10, 5))
        self.assertTrue(point["attainable"])
        self.assertAlmostEqual(point["fpr"], 0.05)

    def test_ties_are_flagged_together(self):
        # Six negatives tie at the top: flagging them would refuse 6%, so the threshold moves above them.
        negatives = [0.0] * 94 + [1.0] * 6
        positives = [1.0, 1.0, 2.0]
        point = S.operating_point(positives, negatives, 0.05)
        self.assertEqual(point["threshold"], 2.0)
        self.assertEqual(point["tp"], 1)
        self.assertEqual(point["fp"], 0)

    def test_not_attainable(self):
        point = S.operating_point([1.0] * 11, [1.0] * 110 + [0.0] * 28, 0.05)
        self.assertFalse(point["attainable"])
        self.assertEqual(point["tpr"], 0.0)
        self.assertAlmostEqual(point["lowest_flagging_fpr"], 110 / 138)

    def test_no_negatives(self):
        self.assertFalse(S.operating_point([1.0], [], 0.05)["attainable"])

    def test_brute_force_agrees(self):
        rng = random.Random(5)
        for _ in range(50):
            neg = [rng.randrange(6) for _ in range(rng.randrange(5, 60))]
            pos = [rng.randrange(8) for _ in range(rng.randrange(1, 20))]
            point = S.operating_point(pos, neg, 0.05)
            best = None
            for t in sorted(set(pos) | set(neg)) + [math.inf]:
                if sum(s >= t for s in neg) / len(neg) <= 0.05:
                    best = t
                    break
            self.assertEqual(point["threshold"], best)
            self.assertEqual(point["tp"], sum(s >= best for s in pos))


if __name__ == "__main__":
    unittest.main()
