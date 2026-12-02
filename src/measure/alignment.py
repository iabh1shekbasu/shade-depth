"""Alignment, raw-output conversion, and mask utilities shared across experiments."""

from __future__ import annotations

import numpy as np
from scipy import ndimage


def raw_to_depth_proxy(raw: np.ndarray, raw_output_type: str, eps: float = 1e-4) -> np.ndarray:
    """Convert raw model depth or disparity predictions to a positive depth proxy.

    Args:
        raw: 2D (H, W) or 3D (T, H, W) float array from a depth model.
        raw_output_type: One of ``metric_depth``, ``depth``, ``affine_depth``, or ``disparity``.
        eps: Floor applied before inverting disparity predictions.

    Returns:
        Float64 array where larger values correspond to farther scene points.
    """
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
    """Fit least-squares affine alignment ``a * proxy + b`` onto ground-truth depth.

    Metric models (``raw_output_type == "metric_depth"``) are returned directly in
    metres with ``(a=1.0, b=0.0)`` so primary metric readouts never fit to GT.

    Args:
        pred: Raw model output array matching ``gt_depth`` shape.
        gt_depth: Ground-truth pinhole camera depth Z in metres.
        bg_mask: Boolean mask of non-target background pixels used for fitting.
        raw_output_type: Native output convention of the model.

    Returns:
        Tuple ``(aligned_depth, scale_a, shift_b)``.
    """
    proxy = raw_to_depth_proxy(pred, raw_output_type)
    if raw_output_type == "metric_depth":
        return proxy, 1.0, 0.0
    valid = np.asarray(bg_mask, dtype=bool) & np.isfinite(proxy) & np.isfinite(gt_depth) & (gt_depth > 0.0)
    if raw_output_type == "disparity":
        valid = valid & (np.asarray(pred, dtype=np.float64) > 1e-2)
    if np.count_nonzero(valid) < 16:
        return proxy, 1.0, 0.0
    x = proxy[valid]
    y = np.asarray(gt_depth, dtype=np.float64)[valid]
    hi_cut = float(np.percentile(x, 98.0))
    keep = x <= hi_cut
    if np.count_nonzero(keep) >= 16:
        x = x[keep]
        y = y[keep]
    design = np.column_stack([x, np.ones_like(x)])
    coef, _, _, _ = np.linalg.lstsq(design, y, rcond=None)
    a, b = float(coef[0]), float(coef[1])
    return a * proxy + b, a, b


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
