"""Experiment 1 readouts: cast-shadow pull (S1 - N2) and N2 lighting decomposition."""

from __future__ import annotations

import numpy as np

from src.measure.alignment import affine_align_to_gt, erode_mask, masked_median
from src.stats.bootstrap import bootstrap_ci


def ball_depth_readout(
    raw_pred: np.ndarray,
    gt_depth: np.ndarray,
    ball_mask: np.ndarray,
    bg_mask: np.ndarray,
    raw_output_type: str,
    erode_px: int = 2,
) -> float:
    """Compute aligned (or metric) median depth of the floating sphere."""
    aligned, _, _ = affine_align_to_gt(raw_pred, gt_depth, bg_mask, raw_output_type)
    core_ball = erode_mask(ball_mask, pixels=erode_px)
    return masked_median(aligned, core_ball)


def cast_shadow_pull(
    z_s1_by_room: np.ndarray,
    z_n2_by_room: np.ndarray,
    n_bootstrap: int = 10000,
    seed: int = 42,
) -> dict[str, float]:
    """Compute paired cast-shadow depth pull (S1 - N2) across rooms with 95% bootstrap CI.

    Args:
        z_s1_by_room: Array of shape ``(n_rooms,)`` or ``(n_rooms, n_cells)`` for condition S1.
        z_n2_by_room: Matched array for condition N2 (identical lighting, no ball shadow).
        n_bootstrap: Number of bootstrap resamples across rooms.
        seed: Random seed for percentile bootstrap.

    Returns:
        Dictionary with ``pull_m``, ``ci_low``, and ``ci_high`` in metres.
    """
    s1 = np.asarray(z_s1_by_room, dtype=np.float64)
    n2 = np.asarray(z_n2_by_room, dtype=np.float64)
    diff = s1 - n2
    room_pull = diff.mean(axis=-1) if diff.ndim > 1 else diff
    est, lo, hi = bootstrap_ci(room_pull, np.mean, n_resamples=n_bootstrap, seed=seed)
    return {"pull_m": est, "ci_low": lo, "ci_high": hi}


def _ols_slope(x: np.ndarray, y: np.ndarray) -> float:
    """Return OLS slope of y on x."""
    xc = x - np.mean(x)
    denom = float(np.dot(xc, xc))
    if denom <= 1e-12:
        return 0.0
    return float(np.dot(xc, y - np.mean(y)) / denom)


def shadow_slope_decomposition(
    shadow_offsets: np.ndarray,
    z_s1_grid: np.ndarray,
    z_n2_grid: np.ndarray,
    n_bootstrap: int = 10000,
    seed: int = 42,
) -> dict[str, float]:
    """Decompose raw shadow-position regression slope into lighting (N2) + shadow pull.

    Args:
        shadow_offsets: Array ``(s - h)`` matching the trailing axis of the depth grids.
        z_s1_grid: Shape ``(n_rooms, n_cells)`` ball depths in S1 (cast shadow present).
        z_n2_grid: Shape ``(n_rooms, n_cells)`` ball depths in N2 (no shadow, same lighting).
        n_bootstrap: Number of room-level bootstrap resamples.
        seed: Random seed.

    Returns:
        Dictionary containing ``slope_s1``, ``slope_n2``, ``delta_slope``, and 95% CIs.
    """
    x = np.asarray(shadow_offsets, dtype=np.float64).ravel()
    s1 = np.asarray(z_s1_grid, dtype=np.float64)
    n2 = np.asarray(z_n2_grid, dtype=np.float64)
    if s1.ndim == 1:
        s1 = s1[None, :]
        n2 = n2[None, :]
    slopes_s1 = np.array([_ols_slope(x, row.ravel()) for row in s1], dtype=np.float64)
    slopes_n2 = np.array([_ols_slope(x, row.ravel()) for row in n2], dtype=np.float64)
    est_s1, lo_s1, hi_s1 = bootstrap_ci(slopes_s1, np.mean, n_resamples=n_bootstrap, seed=seed)
    est_n2, lo_n2, hi_n2 = bootstrap_ci(slopes_n2, np.mean, n_resamples=n_bootstrap, seed=seed)
    est_d, lo_d, hi_d = bootstrap_ci(slopes_s1 - slopes_n2, np.mean, n_resamples=n_bootstrap, seed=seed)
    return {
        "slope_s1": est_s1,
        "slope_s1_ci_low": lo_s1,
        "slope_s1_ci_high": hi_s1,
        "slope_n2": est_n2,
        "slope_n2_ci_low": lo_n2,
        "slope_n2_ci_high": hi_n2,
        "delta_slope": est_d,
        "delta_slope_ci_low": lo_d,
        "delta_slope_ci_high": hi_d,
    }
