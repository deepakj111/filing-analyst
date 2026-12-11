"""Bootstrap confidence intervals and paired tests for per-question scores."""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

SEED = 20261128


def bootstrap_ci(
    values: Sequence[float], n_resamples: int = 2000, alpha: float = 0.05
) -> tuple[float, float]:
    """Percentile bootstrap interval for the mean."""
    x = np.asarray(values, dtype=float)
    if len(x) == 0:
        return (float("nan"), float("nan"))
    rng = np.random.default_rng(SEED)
    means = rng.choice(x, size=(n_resamples, len(x)), replace=True).mean(axis=1)
    lo, hi = np.quantile(means, [alpha / 2, 1 - alpha / 2])
    return (float(lo), float(hi))


def _binomial_cdf(k: int, n: int, p: float) -> float:
    """P(X <= k) for X ~ Binomial(n, p), summed in logs so large n does not overflow."""
    if p <= 0.0:
        return 1.0
    if p >= 1.0:
        return 1.0 if k >= n else 0.0
    log_p, log_q = math.log(p), math.log1p(-p)
    terms = (
        math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * log_p
        + (n - i) * log_q
        for i in range(k + 1)
    )  # fmt: skip
    return min(1.0, sum(math.exp(t) for t in terms))


def exact_ci(successes: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    """Clopper-Pearson interval for a proportion (D-049).

    Near 0 or 1 the percentile bootstrap fails: no resample of 195 right out of 196 can
    score above 1.0, so its upper end sits at 1.0 and its lower end is too high. This
    interval inverts the binomial test, so it covers at least 1 - alpha for every p.
    """
    if not 0 <= successes <= n or n == 0:
        raise ValueError(f"need 0 <= successes <= n and n > 0, got {successes} of {n}")

    def p_where(k: int, target: float) -> float:
        """The p at which P(X <= k) falls to `target`; it falls as p grows. Bisection."""
        lo, hi = 0.0, 1.0
        for _ in range(100):
            mid = (lo + hi) / 2
            if _binomial_cdf(k, n, mid) > target:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    # Lower end: P(X >= successes) = alpha / 2, that is P(X <= successes - 1) = 1 - alpha / 2.
    lower = 0.0 if successes == 0 else p_where(successes - 1, 1 - alpha / 2)
    # Upper end: P(X <= successes) = alpha / 2.
    upper = 1.0 if successes == n else p_where(successes, alpha / 2)
    return (lower, upper)


def paired_bootstrap_diff(
    a: Sequence[float], b: Sequence[float], n_resamples: int = 2000, alpha: float = 0.05
) -> tuple[float, float, float]:
    """Mean of (b - a) over the same questions, with a percentile interval.

    Pairing removes question difficulty from the comparison, so it detects
    smaller real differences than comparing two independent intervals.
    """
    d = np.asarray(b, dtype=float) - np.asarray(a, dtype=float)
    lo, hi = bootstrap_ci(d.tolist(), n_resamples, alpha)
    return (float(d.mean()), lo, hi)


def mcnemar_exact(wins: int, losses: int) -> float:
    """Two-sided exact McNemar p-value from the discordant pairs.

    `wins` are questions only the second system gets right, `losses` those only
    the first does. Under no difference each discordant pair is a fair coin.
    """
    n = wins + losses
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(min(wins, losses) + 1)) / (1 << n)
    return min(1.0, 2 * tail)
