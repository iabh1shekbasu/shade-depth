"""Experiment 5 readouts: calibrated corridor depth ratio R and contact-shadow multiplier."""

from __future__ import annotations

import numpy as np

from src.measure.alignment import erode_mask, masked_median


def corridor_depth_ratio(
    depth_map: np.ndarray,
    near_mask: np.ndarray,
    far_mask: np.ndarray,
    erode_px: int = 2,
) -> float:
    """Compute front-surface median depth ratio ``R = Z_far / Z_near`` for matched-size spheres."""
    z = np.asarray(depth_map, dtype=np.float64)
    z_near = masked_median(z, erode_mask(near_mask, pixels=erode_px))
    z_far = masked_median(z, erode_mask(far_mask, pixels=erode_px))
    if not np.isfinite(z_near) or abs(z_near) < 1e-6:
        return float("nan")
    return float(z_far / z_near)


def shadow_log_multiplier(r_with_shadow: float, r_no_shadow: float) -> float:
    """Compute log contact-shadow grounding multiplier ``log(R_shadow) / log(R_noshadow)``."""
    if r_with_shadow <= 0.0 or r_no_shadow <= 0.0:
        return float("nan")
    denom = float(np.log(r_no_shadow))
    if abs(denom) < 1e-8:
        return float("nan")
    return float(np.log(r_with_shadow) / denom)
