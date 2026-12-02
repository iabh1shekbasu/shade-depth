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


def bootstrap_diff_ci(
    a: np.ndarray,
    b: np.ndarray,
    n_resamples: int = 10000,
    alpha: float = 0.05,
    seed: int = 101,
) -> tuple[float, float, float]:
    """Compute two-sample mean difference ``mean(a) - mean(b)`` with percentile bootstrap CI."""
    arr_a = np.asarray(a, dtype=np.float64)
    arr_a = arr_a[np.isfinite(arr_a)]
    arr_b = np.asarray(b, dtype=np.float64)
    arr_b = arr_b[np.isfinite(arr_b)]
    if arr_a.size < 2 or arr_b.size < 2:
        return (float("nan"), float("nan"), float("nan"))
    pt = float(arr_a.mean() - arr_b.mean())
    rng = np.random.default_rng(seed)
    ia = rng.integers(0, arr_a.size, size=(n_resamples, arr_a.size))
    ib = rng.integers(0, arr_b.size, size=(n_resamples, arr_b.size))
    diffs = arr_a[ia].mean(axis=1) - arr_b[ib].mean(axis=1)
    lo = float(np.percentile(diffs, 100.0 * alpha / 2.0))
    hi = float(np.percentile(diffs, 100.0 * (1.0 - alpha / 2.0)))
    return (pt, lo, hi)


def holm_bonferroni(p_values: list[float] | np.ndarray, alpha: float = 0.05) -> tuple[np.ndarray, np.ndarray]:
    """Apply step-down Holm-Bonferroni family-wise error control (ignoring non-finite entries).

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
    order = sorted(range(m), key=lambda i: float(p[i]) if np.isfinite(p[i]) else 2.0)
    valid_m = int(np.sum(np.isfinite(p)))
    adjusted = np.full(m, np.nan, dtype=np.float64)
    running_max = 0.0
    rank = 0
    for idx in order:
        val_p = float(p[idx])
        if not np.isfinite(val_p):
            continue
        adj = min(1.0, max(running_max, val_p * (valid_m - rank)))
        adjusted[idx] = adj
        running_max = adj
        rank += 1
    rejected = np.isfinite(adjusted) & (adjusted < alpha)
    return adjusted, rejected


def paired_permutation_p(
    diffs: np.ndarray,
    n_perm: int = 10000,
    seed: int = 42,
) -> float:
    """Compute a two-sided paired sign-flip permutation p-value."""
    arr = np.asarray(diffs, dtype=np.float64)
    arr = arr[np.isfinite(arr)]
    if arr.size == 0:
        return 1.0
    obs = abs(float(arr.mean()))
    rng = np.random.default_rng(seed)
    signs = rng.choice(np.array([-1.0, 1.0]), size=(n_perm, arr.size))
    perm_means = np.abs((signs * arr[None, :]).mean(axis=1))
    return float((np.sum(perm_means >= obs) + 1.0) / (n_perm + 1.0))


def perm_test_worlds_omnibus(
    vals_by_group: dict[str, np.ndarray],
    group_order: tuple[str, ...] | None = None,
    n_perm: int = 10000,
    seed: int = 777,
) -> tuple[float, float]:
    """Run non-parametric permutation ANOVA (between-group sum of squares) across 3D worlds.

    Ported from ``exp2b_factorial/analyze_exp2b.py`` to test whether a model's cue weight
    varies significantly across environments (H3).

    Returns:
        Tuple ``(observed_ss_between, permutation_p_value)``.
    """
    keys = list(group_order) if group_order is not None else sorted(vals_by_group.keys())
    groups = []
    for k in keys:
        if k in vals_by_group:
            g = np.asarray(vals_by_group[k], dtype=np.float64)
            g = g[np.isfinite(g)]
            if g.size >= 2:
                groups.append(g)
    if len(groups) < 2:
        return float("nan"), float("nan")
    all_v = np.concatenate(groups)
    ns = [g.size for g in groups]
    grand = float(all_v.mean())
    obs_ssb = float(sum(g.size * (float(g.mean()) - grand) ** 2 for g in groups))
    rng = np.random.default_rng(seed)
    cuts = np.cumsum(ns)[:-1]
    ge = 0
    for _ in range(n_perm):
        perm = rng.permutation(all_v)
        parts = np.split(perm, cuts)
        ssb = sum(p.size * (float(p.mean()) - grand) ** 2 for p in parts)
        if ssb >= obs_ssb - 1e-12:
            ge += 1
    p_val = float((ge + 1) / (n_perm + 1))
    return obs_ssb, p_val


def perm_test_two_group(
    a: np.ndarray,
    b: np.ndarray,
    n_perm: int = 10000,
    seed: int = 888,
) -> float:
    """Compute a two-sided independent two-group permutation p-value on difference of means."""
    arr_a = np.asarray(a, dtype=np.float64)
    arr_a = arr_a[np.isfinite(arr_a)]
    arr_b = np.asarray(b, dtype=np.float64)
    arr_b = arr_b[np.isfinite(arr_b)]
    if arr_a.size < 2 or arr_b.size < 2:
        return float("nan")
    obs = abs(float(arr_a.mean() - arr_b.mean()))
    comb = np.concatenate([arr_a, arr_b])
    na = arr_a.size
    rng = np.random.default_rng(seed)
    ge = 0
    for _ in range(n_perm):
        p = rng.permutation(comb)
        if abs(float(p[:na].mean() - p[na:].mean())) >= obs - 1e-12:
            ge += 1
    return float((ge + 1) / (n_perm + 1))


def circular_mean_deg(angles_deg: np.ndarray) -> tuple[float, float]:
    """Compute circular mean angle (degrees in [-180, 180)) and resultant length R."""
    rad = np.deg2rad(np.asarray(angles_deg, dtype=np.float64))
    sin_m = float(np.mean(np.sin(rad)))
    cos_m = float(np.mean(np.cos(rad)))
    mean_deg = float(np.rad2deg(np.arctan2(sin_m, cos_m)))
    resultant = float(np.hypot(sin_m, cos_m))
    return mean_deg, resultant
