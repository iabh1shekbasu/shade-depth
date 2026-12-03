"""Alignment, 2-pass robust affine fitting, raw-output conversion, and mask utilities."""

from __future__ import annotations

import numpy as np
from scipy import ndimage


def _ols_1d(u: np.ndarray, v: np.ndarray) -> tuple[float, float]:
    """Return 1D least-squares ``(slope, intercept)`` fitting ``v = slope * u + intercept``."""
    um = float(u.mean())
    vm = float(v.mean())
    du = u - um
    den = float(np.dot(du, du))
    if den < 1e-12:
        return float("nan"), float("nan")
    a = float(np.dot(du, v - vm) / den)
    return a, float(vm - a * um)


def fit_affine_2pass(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """Fit 2-pass robust linear regression ``y = a * x + b`` trimming the worst 5% residuals.

    Ported from the archive Exp 1 / Exp 4 / Exp 3 / Exp 2 alignment routines.
    """
    xv = np.asarray(x, dtype=np.float64)
    yv = np.asarray(y, dtype=np.float64)
    ok = np.isfinite(xv) & np.isfinite(yv)
    xv, yv = xv[ok], yv[ok]
    if xv.size < 30:
        return float("nan"), float("nan")
    a, b = _ols_1d(xv, yv)
    if not np.isfinite(a):
        return float("nan"), float("nan")
    res = np.abs(yv - (a * xv + b))
    keep = res <= np.quantile(res, 0.95)
    if np.count_nonzero(keep) < 16:
        return a, b
    return _ols_1d(xv[keep], yv[keep])


def align_depth_map(
    raw: np.ndarray,
    raw_output_type: str,
    gt_z: np.ndarray,
    bg_mask: np.ndarray,
    force_align: bool = False,
) -> np.ndarray:
    """Align a model prediction onto ground-truth depth ``gt_z`` using background pixels only.

    - ``disparity``: fits ``raw = sl * (1 / gt_z) + ic`` with 2-pass trimming, then inverts
      ``1 / ((raw - ic) / sl)`` back to metres.
    - ``metric_depth`` with ``force_align=False``: returns raw uncalibrated metres.
    - ``depth``, ``affine_depth``, or ``metric_depth`` with ``force_align=True``: fits
      ``raw = sl * gt_z + ic`` with 2-pass trimming and returns ``(raw - ic) / sl``.
    """
    arr = np.asarray(raw, dtype=np.float64)
    bg = np.asarray(bg_mask, dtype=bool) & np.isfinite(arr) & np.isfinite(gt_z) & (gt_z > 1e-3)
    if raw_output_type == "disparity":
        x = 1.0 / np.clip(gt_z[bg], 1e-3, None)
        y = arr[bg]
        sl, ic = fit_affine_2pass(x, y)
        if not np.isfinite(sl) or abs(sl) < 1e-10:
            return np.full_like(arr, np.nan)
        inv = (arr - ic) / sl
        return np.where(inv > 1e-4, 1.0 / np.clip(inv, 1e-4, None), np.nan)
    if raw_output_type == "metric_depth" and not force_align:
        return arr.copy()
    x = gt_z[bg]
    y = arr[bg]
    sl, ic = fit_affine_2pass(x, y)
    if not np.isfinite(sl) or abs(sl) < 1e-10:
        return np.full_like(arr, np.nan)
    return (arr - ic) / sl


def raw_to_depth_proxy(raw: np.ndarray, raw_output_type: str, eps: float = 1e-4) -> np.ndarray:
    """Convert raw model depth or disparity predictions to a positive depth proxy."""
    arr = np.asarray(raw, dtype=np.float64)
    if raw_output_type == "disparity":
        return 1.0 / np.maximum(arr, eps)
    if raw_output_type in ("metric_depth", "depth", "affine_depth"):
        return arr.copy()
    raise ValueError(f"Unsupported depth raw_output_type: {raw_output_type}")


def affine_align_to_gt(
    pred: np.ndarray,
    gt_depth: np.ndarray,
    bg_mask: np.ndarray,
    raw_output_type: str = "disparity",
) -> tuple[np.ndarray, float, float]:
    """Align raw depth/disparity predictions onto GT depth via 2-pass robust background fit."""
    if raw_output_type == "metric_depth":
        return np.asarray(pred, dtype=np.float64).copy(), 1.0, 0.0
    aligned = align_depth_map(pred, raw_output_type, gt_depth, bg_mask, force_align=True)
    bg = np.asarray(bg_mask, dtype=bool) & np.isfinite(aligned) & np.isfinite(gt_depth) & (gt_depth > 1e-3)
    if np.count_nonzero(bg) < 16:
        return aligned, 1.0, 0.0
    a, b = fit_affine_2pass(gt_depth[bg], aligned[bg])
    return aligned, float(a), float(b)


def erode_mask(mask: np.ndarray, pixels: int = 2) -> np.ndarray:
    """Erode a binary mask by ``pixels`` to exclude boundary depth-bleed artifacts."""
    m = np.asarray(mask, dtype=bool)
    if pixels <= 0 or not np.any(m):
        return m
    eroded = ndimage.binary_erosion(m, iterations=pixels)
    return eroded if np.any(eroded) else m


def masked_median(arr: np.ndarray, mask: np.ndarray) -> float:
    """Return the median of finite entries inside a binary mask."""
    sel = np.asarray(mask, dtype=bool) & np.isfinite(arr)
    if not np.any(sel):
        return float("nan")
    return float(np.median(arr[sel]))
