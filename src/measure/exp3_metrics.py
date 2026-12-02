"""Experiment 3 readouts: false ball motion induced by a moving cast shadow."""

from __future__ import annotations

import numpy as np

from src.stats.bootstrap import bootstrap_ci


def false_motion_ratio_pct(
    z_static_ball_moving_light: np.ndarray,
    gt_ref_motion_amplitude: np.ndarray | float,
    n_bootstrap: int = 10000,
    seed: int = 42,
) -> dict[str, float]:
    """Express induced false motion on a stationary ball as % of GT reference motion amplitude.

    Args:
        z_static_ball_moving_light: Array of shape ``(n_layouts, n_frames)`` giving predicted
            aligned (or metric) ball depth across a clip where only the light moves.
        gt_ref_motion_amplitude: Reference ground-truth peak-to-peak depth motion (metres),
            scalar or shape ``(n_layouts,)``.
        n_bootstrap: Number of layout-level bootstrap resamples.
        seed: Random seed.

    Returns:
        Dictionary with ``false_motion_pct``, ``ci_low``, ``ci_high``, and ``max_abs_drift_m``.
    """
    z = np.asarray(z_static_ball_moving_light, dtype=np.float64)
    if z.ndim == 1:
        z = z[None, :]
    amp = np.ptp(z, axis=1)
    ref = np.asarray(gt_ref_motion_amplitude, dtype=np.float64)
    pct_per_layout = 100.0 * amp / np.maximum(ref, 1e-6)
    est, lo, hi = bootstrap_ci(pct_per_layout, np.mean, n_resamples=n_bootstrap, seed=seed)
    return {
        "false_motion_pct": est,
        "ci_low": lo,
        "ci_high": hi,
        "max_abs_drift_m": float(np.max(amp)),
    }
