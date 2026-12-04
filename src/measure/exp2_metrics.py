"""Experiment 2 readouts: calibrated corridor depth ratio R, Brunswik ratio, and Thouless ratio."""

from __future__ import annotations

import math

import numpy as np
from scipy import ndimage

from src.measure.alignment import align_depth_map, erode_mask, masked_median


def corridor_depth_ratio(
    depth_map: np.ndarray,
    near_mask: np.ndarray,
    far_mask: np.ndarray,
    erode_px: int = 3,
) -> float:
    """Compute front-surface median depth ratio ``R = Z_far / Z_near`` for matched-size spheres."""
    z = np.asarray(depth_map, dtype=np.float64)
    z_near = masked_median(z, erode_mask(near_mask, pixels=erode_px))
    z_far = masked_median(z, erode_mask(far_mask, pixels=erode_px))
    if not np.isfinite(z_near) or abs(z_near) < 1e-4:
        return float("nan")
    return float(z_far / z_near)


def brunswik_ratio(r_value: float, r_gt: float = 1.901) -> float:
    """Compute linear Brunswik constancy ratio ``(R - 1) / (R_GT - 1)`` (fractional % of truth)."""
    if not np.isfinite(r_value) or abs(r_gt - 1.0) < 1e-9:
        return float("nan")
    return float((r_value - 1.0) / (r_gt - 1.0))


def thouless_ratio(r_value: float, r_gt: float = 1.901) -> float:
    """Compute logarithmic Thouless constancy ratio ``ln(R) / ln(R_GT)``."""
    if not np.isfinite(r_value) or r_value <= 0.0 or r_gt <= 1.0:
        return float("nan")
    return float(math.log(r_value) / math.log(r_gt))


def shadow_log_multiplier(r_shadow_on: float, r_shadow_off: float) -> float:
    """Compute log shadow multiplier ``log(R_shadow_on) / log(R_shadow_off)``."""
    if r_shadow_on <= 1.001 or r_shadow_off <= 1.001:
        return float("nan")
    return float(math.log(r_shadow_on) / math.log(r_shadow_off))


def measure_corridor_pair(
    pred_shadow_off: np.ndarray,
    pred_shadow_on: np.ndarray,
    mask_near: np.ndarray,
    mask_far: np.ndarray,
    raw_output_type: str,
    gt_z_empty: np.ndarray | None = None,
    r_gt: float = 1.901,
    erode_px: int = 3,
) -> dict[str, float]:
    """Evaluate one calibrated corridor under shadow off vs shadow on.

    Metric models are evaluated in raw metric metres. Relative models (DA3-Large,
    DA3-Mono-Large) are 2-pass affine-aligned to ``gt_z_empty`` over background pixels
    excluding a 6-px dilation around both spheres.
    """
    mn = np.asarray(mask_near, dtype=bool)
    mf = np.asarray(mask_far, dtype=bool)
    if raw_output_type == "metric_depth":
        z_off = np.asarray(pred_shadow_off, dtype=np.float64)
        z_on = np.asarray(pred_shadow_on, dtype=np.float64)
    else:
        if gt_z_empty is None:
            raise ValueError("Relative models in Exp 2 require gt_z_empty for background alignment.")
        gt64 = np.asarray(gt_z_empty, dtype=np.float64)
        bg = (~ndimage.binary_dilation(mn | mf, iterations=6)) & np.isfinite(gt64) & (gt64 > 0.2) & (gt64 < 30.0)
        z_off = align_depth_map(pred_shadow_off, raw_output_type, gt64, bg, force_align=True)
        z_on = align_depth_map(pred_shadow_on, raw_output_type, gt64, bg, force_align=True)
    r_off = corridor_depth_ratio(z_off, mn, mf, erode_px=erode_px)
    r_on = corridor_depth_ratio(z_on, mn, mf, erode_px=erode_px)
    return {
        "R_shadow_off": r_off,
        "R_shadow_on": r_on,
        "brunswik_shadow_off": brunswik_ratio(r_off, r_gt),
        "brunswik_shadow_on": brunswik_ratio(r_on, r_gt),
        "thouless_shadow_off": thouless_ratio(r_off, r_gt),
        "thouless_shadow_on": thouless_ratio(r_on, r_gt),
        "log_mult": shadow_log_multiplier(r_on, r_off),
    }
