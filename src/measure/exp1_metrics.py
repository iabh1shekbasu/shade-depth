"""Experiment 1 readouts: cast-shadow pull w_s(S1 - N2) and N2 room-lighting decomposition."""

from __future__ import annotations

import numpy as np

from src.measure.alignment import align_depth_map, erode_mask, masked_median
from src.stats.bootstrap import bootstrap_ci


def ball_depth_readout(
    raw_pred: np.ndarray,
    gt_depth: np.ndarray,
    ball_mask: np.ndarray,
    bg_mask: np.ndarray,
    raw_output_type: str,
    erode_px: int = 2,
    force_align: bool = True,
) -> float:
    """Compute aligned (or raw metric when ``force_align=False``) median depth of the sphere."""
    aligned = align_depth_map(raw_pred, raw_output_type, gt_depth, bg_mask, force_align=force_align)
    core_ball = erode_mask(ball_mask, pixels=erode_px)
    return masked_median(aligned, core_ball)


def fit_ws_slope(x_sh: np.ndarray, y_pull: np.ndarray) -> tuple[float, float]:
    """Fit 1D linear shadow pull ``y_pull = a + w_s * (s - h)`` returning ``(w_s, r2)``.

    Ported directly from ``exp1b_lighting/analyze_exp1b.py``.
    """
    x = np.asarray(x_sh, dtype=np.float64)
    y = np.asarray(y_pull, dtype=np.float64)
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    if x.size < 4 or float(np.std(x)) < 1e-8:
        return float("nan"), float("nan")
    xm, ym = float(x.mean()), float(y.mean())
    dx = x - xm
    w_s = float(np.dot(dx, y - ym) / np.dot(dx, dx))
    pred = ym + w_s * dx
    ss = float(np.sum((y - ym) ** 2))
    r2 = float(1.0 - np.sum((y - pred) ** 2) / ss) if ss > 1e-12 else 0.0
    return w_s, r2


def fit_2pred_shadow(ball_z: np.ndarray, floor_h: np.ndarray, shadow_s: np.ndarray) -> tuple[float, float]:
    """Fit 2-predictor OLS ``ball_z = w_h * floor_h + w_s * shadow_s + c`` returning ``(w_h, w_s)``.

    Ported directly from ``checks_A/run_check_A1_N2_slope.py``.
    """
    b = np.asarray(ball_z, dtype=np.float64)
    h = np.asarray(floor_h, dtype=np.float64)
    s = np.asarray(shadow_s, dtype=np.float64)
    ok = np.isfinite(b) & np.isfinite(h) & np.isfinite(s)
    if int(np.sum(ok)) < 6:
        return float("nan"), float("nan")
    design = np.stack([h[ok], s[ok], np.ones(int(np.sum(ok)), dtype=np.float64)], axis=1)
    coef, *_ = np.linalg.lstsq(design, b[ok], rcond=None)
    return float(coef[0]), float(coef[1])


def cast_shadow_pull(
    z_s1_by_room: np.ndarray,
    z_n2_by_room: np.ndarray,
    n_bootstrap: int = 10000,
    seed: int = 42,
) -> dict[str, float]:
    """Compute paired mean depth shift (S1 - N2) across rooms with 95% bootstrap CI."""
    s1 = np.asarray(z_s1_by_room, dtype=np.float64)
    n2 = np.asarray(z_n2_by_room, dtype=np.float64)
    diff = s1 - n2
    room_pull = diff.mean(axis=-1) if diff.ndim > 1 else diff
    est, lo, hi = bootstrap_ci(room_pull, np.mean, n_resamples=n_bootstrap, seed=seed)
    return {"pull_m": est, "ci_low": lo, "ci_high": hi}


def shadow_slope_decomposition(
    shadow_offsets: np.ndarray,
    z_s1_grid: np.ndarray,
    z_n2_grid: np.ndarray,
    floor_h_grid: np.ndarray | None = None,
    shadow_s_grid: np.ndarray | None = None,
    n_bootstrap: int = 10000,
    seed: int = 42,
) -> dict[str, float]:
    """Decompose raw 1D S1 shadow slope into N2 room-lighting slope + pure pull (S1 - N2).

    When ``floor_h_grid`` and ``shadow_s_grid`` are supplied, also returns the 2-predictor
    OLS lighting slope ``n2_slope_2p`` controlling linearly for floor-contact depth ``h``.
    """
    x = np.asarray(shadow_offsets, dtype=np.float64)
    s1 = np.asarray(z_s1_grid, dtype=np.float64)
    n2 = np.asarray(z_n2_grid, dtype=np.float64)
    if s1.ndim == 1:
        s1 = s1[None, :]
        n2 = n2[None, :]
    if x.ndim == 1:
        x = np.broadcast_to(x[None, :], s1.shape)

    slopes_s1 = np.array([fit_ws_slope(x[i].ravel(), s1[i].ravel())[0] for i in range(s1.shape[0])], dtype=np.float64)
    slopes_n2 = np.array([fit_ws_slope(x[i].ravel(), n2[i].ravel())[0] for i in range(n2.shape[0])], dtype=np.float64)
    slopes_pull = np.array(
        [fit_ws_slope(x[i].ravel(), (s1[i] - n2[i]).ravel())[0] for i in range(s1.shape[0])],
        dtype=np.float64,
    )
    est_s1, lo_s1, hi_s1 = bootstrap_ci(slopes_s1, np.mean, n_resamples=n_bootstrap, seed=seed)
    est_n2, lo_n2, hi_n2 = bootstrap_ci(slopes_n2, np.mean, n_resamples=n_bootstrap, seed=seed + 1)
    est_p, lo_p, hi_p = bootstrap_ci(slopes_pull, np.mean, n_resamples=n_bootstrap, seed=seed + 2)
    out = {
        "slope_s1": est_s1,
        "slope_s1_ci_low": lo_s1,
        "slope_s1_ci_high": hi_s1,
        "slope_n2": est_n2,
        "slope_n2_ci_low": lo_n2,
        "slope_n2_ci_high": hi_n2,
        "pull_slope": est_p,
        "pull_slope_ci_low": lo_p,
        "pull_slope_ci_high": hi_p,
        "n2_share_1d": float(est_n2 / est_s1) if (np.isfinite(est_s1) and abs(est_s1) > 1e-8) else float("nan"),
    }
    if floor_h_grid is not None and shadow_s_grid is not None:
        h = np.asarray(floor_h_grid, dtype=np.float64)
        s = np.asarray(shadow_s_grid, dtype=np.float64)
        if h.ndim == 1:
            h = np.broadcast_to(h[None, :], n2.shape)
        if s.ndim == 1:
            s = np.broadcast_to(s[None, :], n2.shape)
        s2p = np.array([fit_2pred_shadow(n2[i].ravel(), h[i].ravel(), s[i].ravel())[1] for i in range(n2.shape[0])])
        est_2p, lo_2p, hi_2p = bootstrap_ci(s2p, np.mean, n_resamples=n_bootstrap, seed=seed + 3)
        out["n2_slope_2p"] = est_2p
        out["n2_slope_2p_ci_low"] = lo_2p
        out["n2_slope_2p_ci_high"] = hi_2p
    return out
