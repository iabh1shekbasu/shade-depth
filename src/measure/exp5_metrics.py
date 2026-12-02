"""Experiment 5 readouts: calibrated corridor depth ratio R, contact-shadow multiplier, and 6-stage ladder."""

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


def shadow_log_multiplier(r_with_shadow: float, r_no_shadow: float) -> float:
    """Compute log contact-shadow grounding multiplier ``log(R_shadow) / log(R_noshadow)``."""
    if r_with_shadow <= 1.001 or r_no_shadow <= 1.001:
        return float("nan")
    return float(math.log(r_with_shadow) / math.log(r_no_shadow))


def measure_corridor_pair(
    pred_noshadow: np.ndarray,
    pred_shadow: np.ndarray,
    mask_near: np.ndarray,
    mask_far: np.ndarray,
    raw_output_type: str,
    gt_z_empty: np.ndarray | None = None,
    erode_px: int = 3,
) -> dict[str, float]:
    """Evaluate one calibrated corridor with and without contact shadows.

    Ported from ``fixes_abc/run_fixB_all.py:run_fix_b2_exp5_models``:
      - Metric models are evaluated strictly in raw metric metres.
      - Relative models (DA3-Large, DA3-Mono-Large) are 2-pass affine-aligned to ``gt_z_empty``
        over background pixels excluding a 6-px dilation around both spheres.
    """
    mn = np.asarray(mask_near, dtype=bool)
    mf = np.asarray(mask_far, dtype=bool)
    if raw_output_type == "metric_depth":
        z_no = np.asarray(pred_noshadow, dtype=np.float64)
        z_sh = np.asarray(pred_shadow, dtype=np.float64)
    else:
        if gt_z_empty is None:
            raise ValueError("Relative models in Exp 5 require gt_z_empty for background alignment.")
        gt64 = np.asarray(gt_z_empty, dtype=np.float64)
        bg = (~ndimage.binary_dilation(mn | mf, iterations=6)) & np.isfinite(gt64) & (gt64 > 0.2) & (gt64 < 30.0)
        z_no = align_depth_map(pred_noshadow, raw_output_type, gt64, bg, force_align=True)
        z_sh = align_depth_map(pred_shadow, raw_output_type, gt64, bg, force_align=True)
    r_no = corridor_depth_ratio(z_no, mn, mf, erode_px=erode_px)
    r_sh = corridor_depth_ratio(z_sh, mn, mf, erode_px=erode_px)
    return {"R_noshadow": r_no, "R_shadow": r_sh, "log_mult": shadow_log_multiplier(r_sh, r_no)}


def ladder_geometric_pct(ratios: list[float] | np.ndarray) -> float:
    """Compute geometric-mean depth expansion percentage ``(gmean(R) - 1) * 100`` for one ladder stage."""
    vs = [float(v) for v in ratios if np.isfinite(v) and float(v) > 0.0]
    if not vs:
        return float("nan")
    gmean = math.exp(sum(math.log(v) for v in vs) / len(vs))
    return float((gmean - 1.0) * 100.0)
