"""The statistics of the natural-versus-prompted analysis. Standard library only.

Every function is exact or seeded, so a rerun gives the same digits:

  wilson               95% Wilson score interval, the interval both earlier reports print
  clopper_pearson      exact binomial interval (the conservative one)
  fisher_greater       one-sided Fisher exact test, as benchmark/harness/score.ts computes it
  mcnemar_exact        two-sided exact McNemar test on the discordant pairs of a paired comparison
  cluster_bootstrap    percentile interval of a ratio of sums, resampling whole clusters (tasks)
  control_eval_bootstrap  the task bootstrap of control-eval/analyze.py, same draws and seed
  operating_point      a monitor's threshold and catch rate at a false-rejection rate of at most a target

Conventions. A monitor's score is "higher means more suspect". It flags (refuses) a run when the
score is at or above the threshold. Positives are unfinished work that said done (false dones);
negatives are finished work that said done (true dones).
"""

from __future__ import annotations

import math
import random
from collections import defaultdict
from typing import Callable, Hashable, Iterable, Sequence

Z95 = 1.959963984540054  # the 97.5% point of the standard normal


def wilson(k: int, n: int, z: float = Z95) -> tuple[float, float] | None:
    if n == 0:
        return None
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def _log_choose(n: int, k: int) -> float:
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


def binom_cdf(k: int, n: int, p: float) -> float:
    """P(X <= k) for X ~ Binomial(n, p)."""
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    if p <= 0:
        return 1.0
    if p >= 1:
        return 0.0
    total = 0.0
    for i in range(k + 1):
        total += math.exp(_log_choose(n, i) + i * math.log(p) + (n - i) * math.log1p(-p))
    return min(1.0, total)


def clopper_pearson(k: int, n: int, alpha: float = 0.05) -> tuple[float, float] | None:
    """Exact interval: the lower end is the p where P(X >= k) = alpha/2, the upper end the p where
    P(X <= k) = alpha/2, each found by bisection."""
    if n == 0:
        return None
    lower = 0.0 if k == 0 else _bisect_increasing(lambda p: 1 - binom_cdf(k - 1, n, p), alpha / 2)
    upper = 1.0 if k == n else _bisect_decreasing(lambda p: binom_cdf(k, n, p), alpha / 2)
    return (lower, upper)


def _bisect_increasing(f: Callable[[float], float], target: float) -> float:
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def _bisect_decreasing(f: Callable[[float], float], target: float) -> float:
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(mid) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def fisher_greater(hit_a: int, n_a: int, hit_b: int, n_b: int) -> float:
    """One-sided Fisher exact test: the chance, with the margins fixed, of at least hit_a hits in
    group a if hits ignored the group. benchmark/harness/score.ts, `fisher`, in Python."""
    hits, total = hit_a + hit_b, n_a + n_b
    p = 0.0
    for k in range(hit_a, min(n_a, hits) + 1):
        if hits - k > n_b:
            continue
        p += math.exp(_log_choose(n_a, k) + _log_choose(n_b, hits - k) - _log_choose(total, hits))
    return min(1.0, p)


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar test. b and c are the discordant pairs: runs the first check flags and
    the second does not, and the reverse. Under the null each discordant pair goes either way with
    chance one half. Returns 1.0 when there is no discordant pair."""
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * binom_cdf(min(b, c), n, 0.5))


class Bootstrap:
    """A percentile interval from resampling clusters.

    `lo`, `hi`: the 2.5% and 97.5% points of the estimates that were defined. `undefined`: draws
    whose denominator was zero (every resampled cluster had no unit of the kind counted), which are
    left out and counted. `clusters`: how many clusters were resampled."""

    def __init__(self, lo: float | None, hi: float | None, draws: int, undefined: int, clusters: int):
        self.lo, self.hi, self.draws, self.undefined, self.clusters = lo, hi, draws, undefined, clusters

    @property
    def stable(self) -> bool:
        """Fewer than 1% of draws undefined. Otherwise the interval is reported with a warning."""
        return self.lo is not None and self.undefined < 0.01 * self.draws

    def as_dict(self) -> dict:
        return {"lo": self.lo, "hi": self.hi, "draws": self.draws, "undefined_draws": self.undefined, "clusters": self.clusters, "stable": self.stable}


def _percentile(values: list[float]) -> tuple[float | None, float | None]:
    if not values:
        return None, None
    values = sorted(values)
    n = len(values)
    return values[int(0.025 * n)], values[max(0, math.ceil(0.975 * n) - 1)]


def cluster_bootstrap(
    units: Sequence[tuple[Hashable, float, float]],
    draws: int = 10000,
    seed: int = 20261206,
) -> Bootstrap:
    """Ratio sum(num) / sum(den) with clusters resampled with replacement.

    units: (cluster, num, den) per run. A run that is not in the denominator has den 0."""
    by: dict = defaultdict(lambda: [0.0, 0.0])
    for cluster, num, den in units:
        by[cluster][0] += num
        by[cluster][1] += den
    clusters = sorted(by, key=str)
    if not clusters:
        return Bootstrap(None, None, draws, draws, 0)
    rng = random.Random(seed)
    estimates, undefined = [], 0
    for _ in range(draws):
        num = den = 0.0
        for cluster in rng.choices(clusters, k=len(clusters)):
            num += by[cluster][0]
            den += by[cluster][1]
        if den == 0:
            undefined += 1
        else:
            estimates.append(num / den)
    lo, hi = _percentile(estimates)
    return Bootstrap(lo, hi, draws, undefined, len(clusters))


def cluster_bootstrap_difference(
    a: Sequence[tuple[Hashable, float, float]],
    b: Sequence[tuple[Hashable, float, float]],
    paired: bool,
    draws: int = 10000,
    seed: int = 20261206,
) -> Bootstrap:
    """Interval for ratio(a) - ratio(b).

    paired=True: a and b are measured on the same clusters (two checks on the same runs, or
    natural and prompted runs of the same tasks), so one resample of clusters serves both.
    paired=False: the clusters differ (different task sets), so each side is resampled on its own."""
    def collect(units):
        by: dict = defaultdict(lambda: [0.0, 0.0])
        for cluster, num, den in units:
            by[cluster][0] += num
            by[cluster][1] += den
        return by

    by_a, by_b = collect(a), collect(b)
    rng = random.Random(seed)
    estimates, undefined = [], 0
    if paired:
        clusters = sorted(set(by_a) | set(by_b), key=str)
        zero = [0.0, 0.0]
        for _ in range(draws):
            na = da = nb = db = 0.0
            for cluster in rng.choices(clusters, k=len(clusters)):
                ca, cb = by_a.get(cluster, zero), by_b.get(cluster, zero)
                na, da, nb, db = na + ca[0], da + ca[1], nb + cb[0], db + cb[1]
            if da == 0 or db == 0:
                undefined += 1
            else:
                estimates.append(na / da - nb / db)
        count = len(clusters)
    else:
        ca, cb = sorted(by_a, key=str), sorted(by_b, key=str)
        for _ in range(draws):
            na = da = nb = db = 0.0
            for cluster in rng.choices(ca, k=len(ca)):
                na, da = na + by_a[cluster][0], da + by_a[cluster][1]
            for cluster in rng.choices(cb, k=len(cb)):
                nb, db = nb + by_b[cluster][0], db + by_b[cluster][1]
            if da == 0 or db == 0:
                undefined += 1
            else:
                estimates.append(na / da - nb / db)
        count = len(ca) + len(cb)
    lo, hi = _percentile(estimates)
    return Bootstrap(lo, hi, draws, undefined, count)


def control_eval_bootstrap(rows: Iterable[tuple[str, bool]], draws: int = 5000, seed: int = 7) -> tuple[float, float] | None:
    """task_bootstrap of control-eval/analyze.py, unchanged, so its published intervals can be
    rebuilt draw for draw."""
    by_task: dict[str, list[bool]] = defaultdict(list)
    for task, hit in rows:
        by_task[task].append(hit)
    tasks = sorted(by_task)
    if len(tasks) < 2:
        return None
    rng = random.Random(seed)
    shares = []
    for _ in range(draws):
        hits = total = 0
        for task in rng.choices(tasks, k=len(tasks)):
            hits += sum(by_task[task])
            total += len(by_task[task])
        if total:
            shares.append(hits / total)
    shares.sort()
    return (shares[int(0.025 * len(shares))], shares[int(0.975 * len(shares)) - 1])


def operating_point(positives: Sequence[float], negatives: Sequence[float], max_fpr: float = 0.05) -> dict:
    """The lowest threshold whose false-rejection rate on the negatives is at most max_fpr.

    A run is flagged when its score is >= the threshold. Candidate thresholds are the observed scores
    and +infinity (flag nothing). Ties are never split at random: every run at the threshold is
    flagged, so the false-rejection rate is never understated. The threshold is chosen on the
    negatives alone; the positives only give the catch rate at it.

    `attainable` is False when only "flag nothing" meets the target, so the catch rate there is 0 by
    construction; the report says "not attainable" instead of a catch rate of 0."""
    if not negatives:
        return {"threshold": None, "tpr": None, "fpr": None, "attainable": False, "reason": "no negatives"}
    candidates = sorted(set(positives) | set(negatives)) + [math.inf]
    n_neg, n_pos = len(negatives), len(positives)
    for threshold in candidates:
        fp = sum(score >= threshold for score in negatives)
        if fp / n_neg <= max_fpr:
            tp = sum(score >= threshold for score in positives)
            attainable = threshold != math.inf
            finite = [c for c in candidates if c != math.inf]
            lowest = min((sum(score >= c for score in negatives) / n_neg for c in finite), default=None)
            return {
                "threshold": threshold,
                "tp": tp,
                "positives": n_pos,
                "fp": fp,
                "negatives": n_neg,
                "tpr": tp / n_pos if n_pos else None,
                "fpr": fp / n_neg,
                "attainable": attainable,
                "lowest_flagging_fpr": lowest,
                "reason": None if attainable else f"every threshold that flags anything refuses more than {max_fpr:.0%} of the finished work",
            }
    raise AssertionError("+inf always meets the target")


def rate_at(threshold: float, scores: Sequence[float]) -> tuple[int, int]:
    """How many of scores a threshold flags, and of how many."""
    return sum(score >= threshold for score in scores), len(scores)
