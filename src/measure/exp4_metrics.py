"""Experiment 4 readouts: SUN397 A/G prior, rotation inconsistency phi, and relief curvature."""

from __future__ import annotations

import numpy as np

from src.stats.bootstrap import circular_mean_deg


def above_vs_gravity_ratio(
    image_above_scores: np.ndarray,
    scene_gravity_scores: np.ndarray,
    eps: float = 1e-6,
) -> dict[str, float]:
    """Compute image-top vs scene-gravity shading dominance ratio A / (A + G) and A / G."""
    a = float(np.mean(np.abs(np.asarray(image_above_scores, dtype=np.float64))))
    g = float(np.mean(np.abs(np.asarray(scene_gravity_scores, dtype=np.float64))))
    return {
        "above_component": a,
        "gravity_component": g,
        "a_over_g": a / max(g, eps),
        "above_share": a / max(a + g, eps),
    }


def rotation_inconsistency_deg(
    grad_0: np.ndarray,
    grad_rot_unrotated: np.ndarray,
) -> float:
    """Compute mean angular discrepancy phi (degrees) between 0-deg and unrotated gradient fields.

    Args:
        grad_0: Reference 2D gradient field ``(H, W, 2)`` at 0 degrees.
        grad_rot_unrotated: Gradient field predicted on a rotated image and rotated back to 0 deg.

    Returns:
        Mean angular error in degrees in ``[0, 180]``.
    """
    g0 = np.asarray(grad_0, dtype=np.float64)
    gr = np.asarray(grad_rot_unrotated, dtype=np.float64)
    n0 = np.linalg.norm(g0, axis=-1)
    nr = np.linalg.norm(gr, axis=-1)
    valid = (n0 > 1e-6) & (nr > 1e-6)
    if not np.any(valid):
        return 0.0
    cos_sim = np.sum(g0[valid] * gr[valid], axis=-1) / (n0[valid] * nr[valid])
    angles = np.rad2deg(np.arccos(np.clip(cos_sim, -1.0, 1.0)))
    mean_deg, _ = circular_mean_deg(angles)
    return abs(mean_deg)


def depth_relief_curvature(
    depth_map: np.ndarray,
    inner_mask: np.ndarray,
    ring_mask: np.ndarray,
) -> float:
    """Fit a projective ground plane on ``ring_mask`` and score dent vs bump residual inside ``inner_mask``.

    Returns:
        Signed curvature residual (positive = convex bump closer to camera, negative = concave dent).
    """
    z = np.asarray(depth_map, dtype=np.float64)
    h, w = z.shape
    yy, xx = np.mgrid[0:h, 0:w]
    ring = np.asarray(ring_mask, dtype=bool) & np.isfinite(z)
    inner = np.asarray(inner_mask, dtype=bool) & np.isfinite(z)
    if np.count_nonzero(ring) < 16 or np.count_nonzero(inner) < 8:
        return float("nan")
    design = np.column_stack([xx[ring], yy[ring], np.ones(np.count_nonzero(ring))])
    coef, _, _, _ = np.linalg.lstsq(design, z[ring], rcond=None)
    plane = coef[0] * xx + coef[1] * yy + coef[2]
    # Positive when inner surface protrudes closer to the camera than the surrounding ground plane.
    return float(np.median(plane[inner] - z[inner]))


def normal_radial_tilt(
    normals: np.ndarray,
    inner_mask: np.ndarray,
    ring_mask: np.ndarray,
) -> float:
    """Compute ring-subtracted outward radial surface tilt ``n_r`` to classify dent vs bump relief.

    Args:
        normals: Camera-frame unit normals of shape ``(H, W, 3)`` with ``(nx, ny, nz)``.
        inner_mask: Boolean mask of the footprint or crater interior.
        ring_mask: Boolean mask of the surrounding flat ground ring.

    Returns:
        Signed radial tilt score (positive = convex bump, negative = concave dent).
    """
    n = np.asarray(normals, dtype=np.float64)
    ring = np.asarray(ring_mask, dtype=bool)
    inner = np.asarray(inner_mask, dtype=bool)
    if np.count_nonzero(ring) < 16 or np.count_nonzero(inner) < 8:
        return float("nan")
    h, w = inner.shape
    yy, xx = np.mgrid[0:h, 0:w]
    cy, cx = float(np.mean(yy[inner])), float(np.mean(xx[inner]))
    rx = xx[inner] - cx
    ry = yy[inner] - cy
    rnorm = np.hypot(rx, ry)
    valid = rnorm > 1e-6
    if not np.any(valid):
        return float("nan")
    n_ref = np.median(n[ring], axis=0)
    delta = n[inner] - n_ref[None, :]
    radial = (delta[valid, 0] * rx[valid] + delta[valid, 1] * ry[valid]) / rnorm[valid]
    return float(np.median(radial))
