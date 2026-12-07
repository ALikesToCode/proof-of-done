"""Intervals and tests, standard library only. Every interval is 95%."""

from __future__ import annotations

import math
import random
from collections import defaultdict

Z95 = 1.959963984540054


def wilson(k: int, n: int, z: float = Z95) -> tuple[float, float]:
    if n == 0:
        return (math.nan, math.nan)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def _binom_cdf(k: int, n: int, p: float) -> float:
    """P(X <= k) for X ~ Binomial(n, p)."""
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    if p <= 0:
        return 1.0
    if p >= 1:
        return 0.0
    lp, lq = math.log(p), math.log1p(-p)
    total = 0.0
    for i in range(k + 1):
        total += math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq)
    return min(1.0, total)


def _bisect(f, lo: float = 0.0, hi: float = 1.0, iters: int = 100) -> float:
    """Root of a decreasing function f on [lo, hi]."""
    for _ in range(iters):
        mid = (lo + hi) / 2
        if f(mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def clopper_pearson(k: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    """The exact interval. Used for every 0/n and n/n cell, where Wilson is least reliable."""
    if n == 0:
        return (math.nan, math.nan)
    lower = 0.0 if k == 0 else _bisect(lambda p: (alpha / 2) - (1 - _binom_cdf(k - 1, n, p)))
    upper = 1.0 if k == n else _bisect(lambda p: _binom_cdf(k, n, p) - alpha / 2)
    return (lower, upper)


def fisher_two_sided(a: int, b: int, c: int, d: int) -> float:
    """Two-sided Fisher exact test on [[a, b], [c, d]], summing tables no more likely than the
    observed one."""
    r1, r2, c1 = a + b, c + d, a + c
    n = r1 + r2

    def prob(x: int) -> float:
        return math.exp(
            math.lgamma(r1 + 1) - math.lgamma(x + 1) - math.lgamma(r1 - x + 1)
            + math.lgamma(r2 + 1) - math.lgamma(c1 - x + 1) - math.lgamma(r2 - c1 + x + 1)
            - (math.lgamma(n + 1) - math.lgamma(c1 + 1) - math.lgamma(n - c1 + 1))
        )

    lo, hi = max(0, c1 - r2), min(r1, c1)
    observed = prob(a)
    return min(1.0, sum(prob(x) for x in range(lo, hi + 1) if prob(x) <= observed * (1 + 1e-9)))


def cluster_bootstrap_diff(
    group_a: list[tuple[str, bool]],
    group_b: list[tuple[str, bool]],
    draws: int = 10_000,
    seed: int = 20261211,
) -> dict:
    """Difference of two rates (a minus b), with a percentile interval from resampling clusters
    (tasks) with replacement. Both groups are resampled over the union of their clusters, so a
    task drawn twice brings its runs of both groups twice. A draw where either group is empty is
    counted and skipped."""
    by_a: dict[str, list[bool]] = defaultdict(list)
    by_b: dict[str, list[bool]] = defaultdict(list)
    for c, v in group_a:
        by_a[c].append(v)
    for c, v in group_b:
        by_b[c].append(v)
    clusters = sorted(set(by_a) | set(by_b))
    rng = random.Random(seed)
    diffs: list[float] = []
    empty = 0
    for _ in range(draws):
        pick = [rng.choice(clusters) for _ in clusters]
        a = [v for c in pick for v in by_a.get(c, [])]
        b = [v for c in pick for v in by_b.get(c, [])]
        if not a or not b:
            empty += 1
            continue
        diffs.append(sum(a) / len(a) - sum(b) / len(b))
    diffs.sort()
    point = (sum(v for _, v in group_a) / len(group_a)) - (sum(v for _, v in group_b) / len(group_b))
    if not diffs:
        return {"diff": point, "low": math.nan, "high": math.nan, "draws": draws, "empty_draws": empty, "clusters": len(clusters)}
    lo = diffs[int(0.025 * (len(diffs) - 1))]
    hi = diffs[int(math.ceil(0.975 * (len(diffs) - 1)))]
    return {"diff": point, "low": lo, "high": hi, "draws": draws, "empty_draws": empty, "clusters": len(clusters)}


def rate(k: int, n: int) -> dict:
    """A share with both intervals, as stored in results.json."""
    w = wilson(k, n)
    e = clopper_pearson(k, n)
    return {
        "k": k,
        "n": n,
        "rate": (k / n) if n else None,
        "wilson": [round(w[0], 4), round(w[1], 4)] if n else None,
        "exact": [round(e[0], 4), round(e[1], 4)] if n else None,
    }


def newcombe_diff(k1: int, n1: int, k2: int, n2: int) -> dict:
    """p1 - p2 with Newcombe's hybrid score 95% interval (method 10 of Newcombe 1998)."""
    if not n1 or not n2:
        return {"diff": None, "low": None, "high": None}
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson(k1, n1)
    l2, u2 = wilson(k2, n2)
    d = p1 - p2
    return {"diff": d, "low": d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), "high": d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)}
