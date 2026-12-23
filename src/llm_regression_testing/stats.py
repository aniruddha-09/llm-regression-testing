"""Bootstrap confidence intervals and paired significance tests."""

from __future__ import annotations

import math

import numpy as np
from numpy.typing import NDArray
from scipy import stats as scipy_stats


def paired_deltas(baseline: list[float], candidate: list[float]) -> NDArray[np.float64]:
    if len(baseline) != len(candidate):
        raise ValueError("paired series must be the same length")
    if not baseline:
        return np.asarray([], dtype=np.float64)
    return np.asarray(candidate, dtype=np.float64) - np.asarray(baseline, dtype=np.float64)


def bootstrap_ci(
    deltas: NDArray[np.float64],
    *,
    samples: int = 1000,
    alpha: float = 0.05,
    seed: int = 0,
) -> tuple[float, float, float]:
    if deltas.size == 0:
        return 0.0, 0.0, 0.0
    rng = np.random.default_rng(seed)
    means = np.empty(samples, dtype=np.float64)
    n = deltas.size
    for i in range(samples):
        draw = rng.choice(deltas, size=n, replace=True)
        means[i] = float(np.mean(draw))
    low = float(np.quantile(means, alpha / 2.0))
    high = float(np.quantile(means, 1.0 - alpha / 2.0))
    return float(np.mean(deltas)), low, high


def paired_significance(deltas: NDArray[np.float64]) -> float:
    """Two-sided Wilcoxon signed-rank p-value, with a fallback for tiny samples."""
    if deltas.size == 0:
        return 1.0
    if np.allclose(deltas, 0.0):
        return 1.0
    if deltas.size < 6:
        # Exact sign test for very small paired samples.
        nonzero = deltas[deltas != 0]
        if nonzero.size == 0:
            return 1.0
        wins = int(np.sum(nonzero > 0))
        result = scipy_stats.binomtest(wins, n=nonzero.size, p=0.5, alternative="two-sided")
        return float(result.pvalue)
    try:
        result = scipy_stats.wilcoxon(deltas, zero_method="wilcox", alternative="two-sided")
        p_value = float(result.pvalue)
        if math.isnan(p_value):
            return 1.0
        return p_value
    except ValueError:
        return 1.0


def cohens_kappa(human: list[bool], model: list[bool]) -> float:
    if len(human) != len(model) or not human:
        raise ValueError("label lists must be non-empty and equal length")
    n = len(human)
    agree = sum(1 for h, m in zip(human, model, strict=True) if h == m) / n
    p_h = sum(human) / n
    p_m = sum(model) / n
    chance = p_h * p_m + (1 - p_h) * (1 - p_m)
    if chance == 1.0:
        return 1.0 if agree == 1.0 else 0.0
    return (agree - chance) / (1.0 - chance)


def agreement_rate(human: list[bool], model: list[bool]) -> float:
    if len(human) != len(model) or not human:
        raise ValueError("label lists must be non-empty and equal length")
    return sum(1 for h, m in zip(human, model, strict=True) if h == m) / len(human)


def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n <= 0:
        return 0.0, 0.0
    phat = successes / n
    denom = 1.0 + z**2 / n
    centre = phat + z**2 / (2.0 * n)
    margin = z * math.sqrt((phat * (1.0 - phat) + z**2 / (4.0 * n)) / n)
    low = max(0.0, (centre - margin) / denom)
    high = min(1.0, (centre + margin) / denom)
    return low, high


def pearson_corr(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) != len(ys) or len(xs) < 2:
        return None
    if np.std(xs) == 0 or np.std(ys) == 0:
        return None
    corr = float(np.corrcoef(xs, ys)[0, 1])
    if math.isnan(corr):
        return None
    return corr
