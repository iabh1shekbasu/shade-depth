"""Bootstrap confidence intervals, Holm-Bonferroni correction, permutation and circular tests."""

from __future__ import annotations

from typing import Callable

import numpy as np


def bootstrap_ci(
    values: np.ndarray,
    stat_fn: Callable[[np.ndarray], float] = np.mean,
    n_resamples: int = 10000,
    alpha: float = 0.05,
    seed: int = 42,
) -> tuple[float, float, float]:
    """Compute a point estimate and percentile bootstrap confidence interval.

    Args:
        values: 1D array of independent unit-level observations (rooms, layouts, or scenes).
        stat_fn: Summary statistic applied along the resampled axis.
        n_resamples: Number of bootstrap draws (default 10,000).
        alpha: Two-sided significance level (0.05 gives a 95% CI).
        seed: Random generator seed for reproducibility.

    Returns:
        Tuple ``(estimate, ci_low, ci_high)``.
    """
    arr = np.asarray(values, dtype=np.float64)
    arr = arr[np.isfinite(arr)]
    if arr.size == 0:
        return (float("nan"), float("nan"), float("nan"))
    est = float(stat_fn(arr))
    if arr.size == 1:
        return (est, est, est)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, arr.size, size=(n_resamples, arr.size))
    samples = arr[idx]
    if stat_fn is np.mean:
        boots = samples.mean(axis=1)
    elif stat_fn is np.median:
        boots = np.median(samples, axis=1)
    else:
        boots = np.array([float(stat_fn(row)) for row in samples], dtype=np.float64)
    lo = float(np.percentile(boots, 100.0 * alpha / 2.0))
    hi = float(np.percentile(boots, 100.0 * (1.0 - alpha / 2.0)))
    return (est, lo, hi)


def holm_bonferroni(p_values: list[float] | np.ndarray, alpha: float = 0.05) -> tuple[np.ndarray, np.ndarray]:
    """Apply step-down Holm-Bonferroni family-wise error control.

    Args:
        p_values: Sequence of raw two-sided p-values.
        alpha: Family-wise error rate threshold (default 0.05).

    Returns:
        Tuple ``(adjusted_p, rejected_bool)`` in the input order.
    """
    p = np.asarray(p_values, dtype=np.float64)
    m = p.size
    if m == 0:
        return np.array([], dtype=np.float64), np.array([], dtype=bool)
    order = np.argsort(p)
    adj_sorted = np.empty(m, dtype=np.float64)
    running_max = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, float(p[idx]) * (m - rank))
        running_max = max(running_max, val)
        adj_sorted[rank] = running_max
    adjusted = np.empty(m, dtype=np.float64)
    adjusted[order] = adj_sorted
    return adjusted, adjusted < alpha


def paired_permutation_p(
    diffs: np.ndarray,
    n_perm: int = 10000,
    seed: int = 42,
) -> float:
    """Compute a two-sided paired sign-flip permutation p-value.

    Args:
        diffs: 1D array of paired unit differences.
        n_perm: Number of sign-flip permutations.
        seed: Random generator seed.

    Returns:
        Two-sided Monte Carlo permutation p-value.
    """
    arr = np.asarray(diffs, dtype=np.float64)
    arr = arr[np.isfinite(arr)]
    if arr.size == 0:
        return 1.0
    obs = abs(float(arr.mean()))
    rng = np.random.default_rng(seed)
    signs = rng.choice(np.array([-1.0, 1.0]), size=(n_perm, arr.size))
    perm_means = np.abs((signs * arr[None, :]).mean(axis=1))
    return float((np.sum(perm_means >= obs) + 1.0) / (n_perm + 1.0))


def circular_mean_deg(angles_deg: np.ndarray) -> tuple[float, float]:
    """Compute circular mean angle (degrees in [-180, 180)) and resultant length R."""
    rad = np.deg2rad(np.asarray(angles_deg, dtype=np.float64))
    sin_m = float(np.mean(np.sin(rad)))
    cos_m = float(np.mean(np.cos(rad)))
    mean_deg = float(np.rad2deg(np.arctan2(sin_m, cos_m)))
    resultant = float(np.hypot(sin_m, cos_m))
    return mean_deg, resultant
