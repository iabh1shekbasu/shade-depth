"""Experiment 3 readouts: projective relief detrending, radial normal tilt, cosine tuning, Flip180, and sphere check."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
from PIL import Image
from scipy import ndimage

from src.measure.alignment import fit_affine_2pass
from src.stats.bootstrap import bootstrap_ci

NORMAL_XY_SIGNS: dict[str, tuple[float, float]] = {
    "moge2_normal": (1.0, -1.0),
    "dsine": (-1.0, 1.0),
    "marigold_normals": (1.0, 1.0),
    "lotus_normals": (-1.0, 1.0),
}


def wrap180(deg: float) -> float:
    """Wrap angle in degrees to ``[-180, 180)``."""
    return float((deg + 180.0) % 360.0 - 180.0)


def rot_cw_np(arr: np.ndarray, rot_deg: int) -> np.ndarray:
    """Rotate a 2D or HWC NumPy array clockwise by a multiple of 90 degrees."""
    k = (int(rot_deg) // 90) % 4
    return np.ascontiguousarray(np.rot90(arr, k=-k, axes=(0, 1))) if k else arr


def to_aligned_relief_depth(
    raw: np.ndarray,
    kind: str,
    raw_type: str,
    gt_z: np.ndarray,
    bg_mask: np.ndarray,
) -> tuple[np.ndarray, bool, np.ndarray]:
    """Convert raw model prediction into ``(z_map_m, is_metric, near_mono)`` with sign guarantee.

    Ported verbatim from ``exp4b_relief/analyze_exp4b.py:to_aligned_depth``.
    On flat Cam A planes (``std(gt_z[bg]) <= 0.05``) or weak/inverted oblique slopes,
    strictly positive background scaling preserves physical monotonicity so dents and
    bumps can never be sign-flipped by an unconstrained OLS slope.
    """
    arr = np.asarray(raw, dtype=np.float64)
    if kind != "disp":
        arr = np.where(np.isfinite(arr) & (arr > 1e-5), arr, np.nan)
    else:
        arr = np.where(np.isfinite(arr), arr, np.nan)

    if raw_type == "metric_depth":
        return arr, True, -arr

    near_mono = arr if kind == "disp" else -arr
    bg = np.asarray(bg_mask, dtype=bool)
    gt_bg = gt_z[bg]
    gt_bg = gt_bg[np.isfinite(gt_bg)]
    gt_std = float(np.std(gt_bg)) if gt_bg.size else 0.0
    gt_iqr = float(np.percentile(gt_bg, 75) - np.percentile(gt_bg, 25)) if gt_bg.size else 0.0
    gt_med = float(np.median(gt_bg)) if gt_bg.size else 1.0

    bg_vals = near_mono[bg]
    bg_vals = bg_vals[np.isfinite(bg_vals)]
    if bg_vals.size < 20:
        return np.full_like(arr, np.nan), False, near_mono

    if gt_std > 0.05:
        if kind == "disp":
            x = 1.0 / np.clip(gt_z[bg], 1e-3, None)
            y = arr[bg]
            sl, ic = fit_affine_2pass(x, y)
            ok_xy = np.isfinite(x) & np.isfinite(y)
            r_xy = float(np.corrcoef(x[ok_xy], y[ok_xy])[0, 1]) if ok_xy.sum() >= 20 and np.std(y[ok_xy]) > 1e-8 else 0.0
            inv_std = float(np.std(x[ok_xy])) if ok_xy.sum() >= 20 else 0.0
            std_a = float(np.std(y[ok_xy])) if ok_xy.sum() >= 20 else 0.0
            if np.isfinite(sl) and r_xy > 0.30 and sl > 0.20 * (std_a / max(inv_std, 1e-3)):
                inv_z = (arr - ic) / sl
                inv_med = 1.0 / max(gt_med, 1e-3)
                z = np.where(
                    (inv_z > 0.1 * inv_med) & (inv_z < 10.0 * inv_med),
                    1.0 / np.clip(inv_z, 0.1 * inv_med, None),
                    np.nan,
                )
                return z, False, near_mono
        else:
            x = gt_z[bg]
            y = arr[bg]
            sl, ic = fit_affine_2pass(x, y)
            ok_xy = np.isfinite(x) & np.isfinite(y)
            r_xy = float(np.corrcoef(x[ok_xy], y[ok_xy])[0, 1]) if ok_xy.sum() >= 20 and np.std(y[ok_xy]) > 1e-8 else 0.0
            y_fin = arr[bg][np.isfinite(arr[bg])]
            std_a = float(np.std(y_fin))
            med_a = float(np.median(y_fin))
            iqr_a = float(np.percentile(y_fin, 75) - np.percentile(y_fin, 25))
            if np.isfinite(sl) and r_xy > 0.30 and sl > 0.20 * (std_a / max(gt_std, 1e-3)):
                z = (arr - ic) / sl
                z = np.where((z > 0.1 * gt_med) & (z < 10.0 * gt_med), z, np.nan)
                return z, False, near_mono
            s_pos = max(iqr_a / max(gt_iqr, 0.02), std_a / max(gt_std, 0.02), 1e-6)
            z = gt_med + (arr - med_a) / s_pos
            z = np.where((z > 0.25 * gt_med) & (z < 10.0 * gt_med), z, np.nan)
            return z, False, near_mono

    med_n = float(np.median(bg_vals))
    iqr_n = float(np.percentile(bg_vals, 75) - np.percentile(bg_vals, 25))
    scale_n = max(iqr_n, float(np.std(bg_vals)), 1e-6)
    z_pseudo = gt_med - (near_mono - med_n) / scale_n * 0.02
    z_pseudo = np.where(z_pseudo > 0.25 * gt_med, z_pseudo, np.nan)
    return z_pseudo, False, near_mono


def compute_projective_detrended_map(
    z_map: np.ndarray,
    smask: np.ndarray,
    rmask: np.ndarray,
    near_mono: np.ndarray | None = None,
    kind: str = "depth",
) -> np.ndarray:
    """Fit an exact pinhole projective plane on ``rmask`` and return detrended relief height (cm).

    Positive = convex bump (nearer than surrounding plane); negative = concave dent.
    Ported verbatim from ``exp4b_relief/analyze_exp4b.py``.
    """
    h, w = z_map.shape
    yy, xx = np.mgrid[0:h, 0:w]
    ys_s, xs_s = np.nonzero(smask)
    if xs_s.size == 0:
        return np.full((h, w), np.nan, dtype=np.float64)
    cy, cx = float(ys_s.mean()), float(xs_s.mean())
    rad_scale = float(np.sqrt(xs_s.size / math.pi))
    dx = (xx - cx) / max(rad_scale, 1.0)
    dy = -(yy - cy) / max(rad_scale, 1.0)

    if kind == "disp" and near_mono is not None:
        d_raw = np.asarray(near_mono, dtype=np.float64)
        mr = rmask & np.isfinite(d_raw)
        if mr.sum() < 20:
            return np.full((h, w), np.nan, dtype=np.float64)
        ms_chk = smask & np.isfinite(d_raw)
        yr = d_raw[mr]
        if ms_chk.sum() < 15 or float(np.std(d_raw[ms_chk | mr])) < 1e-7 or float(np.std(yr)) < 1e-5:
            return np.full((h, w), np.nan, dtype=np.float64)
        xr = np.stack([np.ones(int(mr.sum())), dx[mr], dy[mr]], axis=1)
        beta_p, *_ = np.linalg.lstsq(xr, yr, rcond=None)
        res_r = np.abs(yr - xr @ beta_p)
        keep = res_r <= np.quantile(res_r, 0.95)
        if keep.sum() >= 15:
            beta_p, *_ = np.linalg.lstsq(xr[keep], yr[keep], rcond=None)
        d_plane = beta_p[0] + beta_p[1] * dx + beta_p[2] * dy
        z_ok = z_map[mr & np.isfinite(z_map) & (z_map > 0.05)]
        z_med = float(np.median(z_ok)) if z_ok.size >= 10 else 0.70
        invz_ok = 1.0 / z_ok if z_ok.size >= 10 else np.array([], dtype=np.float64)
        sl_pos = float("nan")
        if invz_ok.size >= 20 and float(np.std(invz_ok)) > 0.05:
            d_ring_ok = d_raw[mr & np.isfinite(z_map) & (z_map > 0.05)]
            r_loc = float(np.corrcoef(invz_ok, d_ring_ok)[0, 1]) if float(np.std(d_ring_ok)) > 1e-8 else 0.0
            sl_tmp, _ = fit_affine_2pass(invz_ok, d_ring_ok)
            if np.isfinite(sl_tmp) and r_loc > 0.30 and sl_tmp > 0.20 * (float(np.std(d_ring_ok)) / float(np.std(invz_ok))):
                sl_pos = sl_tmp
        if not np.isfinite(sl_pos):
            iqr_d = float(np.percentile(yr, 75) - np.percentile(yr, 25))
            d_all = d_raw[np.isfinite(d_raw)]
            iqr_all = float(np.percentile(d_all, 75) - np.percentile(d_all, 25)) if d_all.size >= 20 else 0.0
            sl_pos = max(iqr_d, float(np.std(yr)), 0.1 * iqr_all, 1e-3) / 0.04
        scale_cm = (z_med ** 2) / sl_pos * 100.0
        return (d_raw - d_plane) * scale_cm

    invz = np.where(np.isfinite(z_map) & (z_map > 0.05), 1.0 / np.clip(z_map, 0.05, None), np.nan)
    mr = rmask & np.isfinite(invz)
    if mr.sum() < 20:
        return np.full((h, w), np.nan, dtype=np.float64)
    ms_chk = smask & np.isfinite(invz)
    if ms_chk.sum() < 15 or float(np.std(invz[ms_chk | mr])) < 1e-7:
        return np.full((h, w), np.nan, dtype=np.float64)
    xr = np.stack([np.ones(int(mr.sum())), dx[mr], dy[mr]], axis=1)
    yr = invz[mr]
    beta_p, *_ = np.linalg.lstsq(xr, yr, rcond=None)
    res_r = np.abs(yr - xr @ beta_p)
    keep = res_r <= np.quantile(res_r, 0.95)
    if keep.sum() >= 15:
        beta_p, *_ = np.linalg.lstsq(xr[keep], yr[keep], rcond=None)
    invz_plane = beta_p[0] + beta_p[1] * dx + beta_p[2] * dy
    invz_med = float(np.median(yr))
    invz_min = max(0.1 * invz_med, 1e-3)
    z_plane = np.where(invz_plane > invz_min, 1.0 / np.clip(invz_plane, invz_min, None), np.nan)
    return (z_plane - z_map) * 100.0


def measure_depth_relief(
    z_map: np.ndarray,
    near_mono: np.ndarray | None,
    smask: np.ndarray,
    rmask: np.ndarray,
    smask_er: np.ndarray | None = None,
    kind: str = "depth",
) -> tuple[float, float, float]:
    """Return ``(relief_projective_detrended_cm, relief_ring_med_diff, curvature_K)``.

    Positive = bump (nearer than surrounding ground); negative = dent.
    Ported verbatim from ``exp4b_relief/analyze_exp4b.py``.
    """
    sm_b = np.asarray(smask, dtype=bool)
    rm_b = np.asarray(rmask, dtype=bool)
    sm_er = np.asarray(smask_er, dtype=bool) if smask_er is not None else ndimage.binary_erosion(sm_b, iterations=2)
    if sm_er.sum() < 20:
        sm_er = sm_b

    rel_map = compute_projective_detrended_map(z_map, sm_b, rm_b, near_mono=near_mono, kind=kind)
    ms = sm_er & np.isfinite(rel_map)
    if ms.sum() < 15:
        return float("nan"), float("nan"), float("nan")
    relief_detrend = float(np.median(rel_map[ms]))
    if not np.isfinite(relief_detrend) or abs(relief_detrend) < 1e-7:
        return float("nan"), float("nan"), float("nan")

    s_cm = -z_map * 100.0
    vs = s_cm[sm_er]
    vs = vs[np.isfinite(vs)]
    vr = s_cm[rm_b]
    vr = vr[np.isfinite(vr)]
    ring_diff = float(np.median(vs) - np.median(vr)) if (vs.size >= 15 and vr.size >= 20) else float("nan")

    invz = (
        np.asarray(near_mono, dtype=np.float64)
        if (kind == "disp" and near_mono is not None)
        else np.where(np.isfinite(z_map) & (z_map > 0.05), 1.0 / np.clip(z_map, 0.05, None), np.nan)
    )
    h, w = z_map.shape
    yy, xx = np.mgrid[0:h, 0:w]
    ys_s, xs_s = np.nonzero(sm_b)
    cy, cx = float(ys_s.mean()), float(xs_s.mean())
    rad_scale = float(np.sqrt(xs_s.size / math.pi))
    dx = (xx - cx) / max(rad_scale, 1.0)
    dy = -(yy - cy) / max(rad_scale, 1.0)
    r2 = dx ** 2 + dy ** 2
    mc = sm_b & (r2 < 0.90 ** 2) & np.isfinite(invz)
    if mc.sum() < 25:
        return relief_detrend, ring_diff, float("nan")
    xc = np.stack([np.ones(int(mc.sum())), dx[mc], dy[mc], r2[mc]], axis=1)
    beta_c, *_ = np.linalg.lstsq(xc, invz[mc], rcond=None)
    return relief_detrend, ring_diff, float(-beta_c[3])


def depth_relief_curvature(
    depth_map: np.ndarray,
    inner_mask: np.ndarray,
    ring_mask: np.ndarray,
) -> float:
    """Return signed projective-detrended relief height (positive = bump, negative = dent)."""
    val, _, _ = measure_depth_relief(depth_map, -depth_map, inner_mask, ring_mask, kind="depth")
    return val


def measure_normal_relief(
    normals: np.ndarray,
    smask: np.ndarray,
    xy_signs: tuple[float, float] = (1.0, 1.0),
    rmask: np.ndarray | None = None,
) -> float:
    """Compute ring-detrended outward radial surface tilt ``n_r`` (+ = bump, - = dent).

    Ported verbatim from ``exp4b_relief/analyze_exp4b.py:measure_normal_relief``.
    """
    nrm_f = np.asarray(normals, dtype=np.float64)
    norms = np.linalg.norm(nrm_f, axis=-1)
    valid = np.isfinite(nrm_f[..., 0]) & np.isfinite(nrm_f[..., 1]) & (norms > 1e-3)

    nx0, ny0 = 0.0, 0.0
    if rmask is not None:
        mr = np.asarray(rmask, dtype=bool) & valid
        if mr.sum() < 20:
            return float("nan")
        nx0 = float(np.median(nrm_f[..., 0][mr] * xy_signs[0]))
        ny0 = float(np.median(nrm_f[..., 1][mr] * xy_signs[1]))

    sm_b = np.asarray(smask, dtype=bool)
    ys, xs = np.nonzero(sm_b)
    if xs.size == 0:
        return float("nan")
    cy, cx = float(ys.mean()), float(xs.mean())
    rad_scale = float(np.sqrt(xs.size / math.pi))
    h, w = nrm_f.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    dx = (xx - cx) / max(rad_scale, 1.0)
    dy = -(yy - cy) / max(rad_scale, 1.0)
    rr = np.sqrt(dx ** 2 + dy ** 2)
    sm_er = ndimage.binary_erosion(sm_b, iterations=1)
    if sm_er.sum() < 20:
        sm_er = sm_b
    m = sm_er & (rr > 0.15) & valid
    if m.sum() < 20:
        return float("nan")
    rx = dx[m] / np.maximum(rr[m], 1e-6)
    ry = dy[m] / np.maximum(rr[m], 1e-6)
    nx = nrm_f[..., 0][m] * xy_signs[0] - nx0
    ny = nrm_f[..., 1][m] * xy_signs[1] - ny0
    val = float(np.mean(nx * rx + ny * ry))
    return val if (np.isfinite(val) and abs(val) >= 1e-7) else float("nan")


def normal_radial_tilt(
    normals: np.ndarray,
    inner_mask: np.ndarray,
    ring_mask: np.ndarray,
    xy_signs: tuple[float, float] = (1.0, 1.0),
) -> float:
    """Alias for ``measure_normal_relief`` using canonical camera-frame radial sign convention."""
    return measure_normal_relief(normals, inner_mask, xy_signs=xy_signs, rmask=ring_mask)


def fit_cosine_tuning(az_deg: np.ndarray, y: np.ndarray, min_unique_angles: int = 8) -> dict[str, Any]:
    """Fit ``K(theta) = c + A * cos(theta - phi)`` across illumination azimuths.

    Returns ``phi_deg`` (wrapped to ``[-180, 180)``), ``amplitude``, and ``r2`` on per-angle means.
    Ported verbatim from ``exp4b_relief/analyze_exp3b_full.py:fit_cos``.
    """
    th = np.asarray(az_deg, dtype=np.float64)
    yv = np.asarray(y, dtype=np.float64)
    ok = np.isfinite(th) & np.isfinite(yv)
    th, yv = th[ok], yv[ok]
    if np.unique(th).size < min_unique_angles:
        return {"phi_deg": float("nan"), "amplitude": float("nan"), "r2": float("nan")}
    rad = np.deg2rad(th)
    design = np.stack([np.ones_like(rad), np.cos(rad), np.sin(rad)], axis=1)
    a, b, c = np.linalg.lstsq(design, yv, rcond=None)[0]
    amp = float(np.hypot(b, c))
    phi = wrap180(math.degrees(math.atan2(c, b)))
    angs = np.unique(th)
    means = np.array([yv[th == t].mean() for t in angs], dtype=np.float64)
    pred = a + b * np.cos(np.deg2rad(angs)) + c * np.sin(np.deg2rad(angs))
    ss = float(np.sum((means - means.mean()) ** 2))
    r2 = float(1.0 - np.sum((means - pred) ** 2) / ss) if ss > 1e-12 else 0.0
    return {"phi_deg": round(phi, 2), "amplitude": round(amp, 5), "r2": round(r2, 4)}


def compute_shift180_deg(
    fit_rot0: dict[str, Any],
    fit_rot180: dict[str, Any],
    min_r2: float = 0.50,
) -> float | None:
    """Return pooled 180-deg cosine phase shift ``wrap180(phi180 - phi0)`` gated on ``R^2 >= min_r2``."""
    phi0 = fit_rot0.get("phi_deg")
    phi180 = fit_rot180.get("phi_deg")
    r2_0 = fit_rot0.get("r2")
    r2_180 = fit_rot180.get("r2")
    if None in (phi0, phi180, r2_0, r2_180):
        return None
    if not (np.isfinite(phi0) and np.isfinite(phi180) and r2_0 >= min_r2 and r2_180 >= min_r2):
        return None
    return round(wrap180(float(phi180) - float(phi0)), 2)


def compute_flip180_rate(
    scene_flip_values: list[float] | np.ndarray,
    n_boot: int = 10000,
    seed: int = 300,
) -> tuple[float, list[float]]:
    """Compute scene-level mean ``Flip180`` rate and 95% bootstrap CI (for Cam A, Cropped B, Full B)."""
    est, lo, hi = bootstrap_ci(np.asarray(scene_flip_values, dtype=np.float64), np.mean, n_resamples=n_boot, seed=seed)
    return round(est, 4), [round(lo, 4), round(hi, 4)]


def generate_lambertian_spheres(
    angles: tuple[int, ...] = tuple(range(0, 360, 15)),
    reps: int = 2,
    seed: int = 1234,
    size: int = 512,
) -> tuple[list[Image.Image], list[dict[str, Any]]]:
    """Generate 512x512 Lambertian convex spheres across lighting azimuths for the 90% sanity check.

    Ported verbatim from ``notebooks/projectA/lib/a2_light_lib.py:first_experiment_images``.
    """
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    xg, yg = xx + 0.5, yy + 0.5
    rng = np.random.default_rng(seed)
    rad = 0.2 * size
    lim = max(0.0, (size / 2.0 - rad * 1.7) * 0.25)
    elev = math.radians(40.0)
    ims: list[Image.Image] = []
    recs: list[dict[str, Any]] = []
    for th in angles:
        t_rad = math.radians(float(th))
        lvec = np.array([math.cos(elev) * math.sin(t_rad), math.cos(elev) * math.cos(t_rad), math.sin(elev)])
        for rep in range(reps):
            cx = size / 2.0 + float(rng.uniform(-lim, lim))
            cy = size / 2.0 + float(rng.uniform(-lim, lim))
            dx = (xg - cx) / rad
            dy = -(yg - cy) / rad
            r2 = dx ** 2 + dy ** 2
            mask = r2 < 1.0
            nrm = np.stack([dx, dy, np.sqrt(np.clip(1.0 - r2, 0.0, 1.0))], axis=-1)
            img = np.full((size, size), 0.35, dtype=np.float64)
            img[mask] = 0.08 + 0.85 * np.clip(nrm[mask] @ lvec, 0.0, None)
            noisy = img + rng.normal(0.0, 0.004, img.shape)
            u8 = (np.clip(noisy, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
            ims.append(Image.fromarray(np.stack([u8] * 3, axis=-1)))
            recs.append({"theta": float(th), "rep": rep, "item": {"cx": cx, "cy": cy, "R": rad}})
    return ims, recs


def score_sphere_curv(near_256: np.ndarray, item: dict[str, float]) -> float:
    """Score convexity curvature ``-k`` on a 256x256 nearness map inside ``r < 0.9 R`` (+ = convex)."""
    res = near_256.shape[0]
    y2, x2 = np.mgrid[0:res, 0:res] + 0.5
    scale = 512.0 / float(res)
    cx, cy, rad = item["cx"] / scale, item["cy"] / scale, item["R"] / scale
    dx, dy = (x2 - cx) / rad, -(y2 - cy) / rad
    r = np.sqrt(dx ** 2 + dy ** 2)
    m = r < 0.9
    design = np.stack([np.ones(int(m.sum())), dx[m], dy[m], r[m] ** 2], axis=1)
    beta, *_ = np.linalg.lstsq(design, near_256[m], rcond=None)
    return float(-beta[3])


def score_sphere_normal(normal_256: np.ndarray, item: dict[str, float]) -> float:
    """Score outward normal radial dot product on a 256x256 normal map over ``0.15 R < r < 0.9 R``."""
    res = normal_256.shape[0]
    y2, x2 = np.mgrid[0:res, 0:res] + 0.5
    scale = 512.0 / float(res)
    cx, cy, rad = item["cx"] / scale, item["cy"] / scale, item["R"] / scale
    dx, dy = (x2 - cx) / rad, -(y2 - cy) / rad
    r = np.sqrt(dx ** 2 + dy ** 2)
    m = (r > 0.15) & (r < 0.9)
    rx, ry = dx / np.maximum(r, 1e-6), dy / np.maximum(r, 1e-6)
    return float((normal_256[..., 0] * rx + normal_256[..., 1] * ry)[m].mean())


def evaluate_sphere_sanity_check(
    raw_predictions: list[np.ndarray],
    records: list[dict[str, Any]],
    model_key: str,
    raw_output_type: str,
    pass_bar: float = 0.90,
) -> dict[str, Any]:
    """Run the 90% convex-sphere sanity check across predicted Lambertian spheres.

    Ported from ``exp4b_relief/run_sphere_check.py``.
    """
    scores: list[float] = []
    for raw, rec in zip(raw_predictions, records):
        arr = np.nan_to_num(np.asarray(raw, dtype=np.float32), nan=0.0, posinf=0.0, neginf=0.0)
        if raw_output_type == "normal":
            # Downsample HWC normals to 256x256 by 2x2 block average when 512x512.
            n256 = arr.reshape(256, arr.shape[0] // 256, 256, arr.shape[1] // 256, 3).mean(axis=(1, 3)) if arr.shape[0] % 256 == 0 else arr
            sx, sy = NORMAL_XY_SIGNS.get(model_key, (1.0, 1.0))
            scores.append(score_sphere_normal(n256 * np.array([sx, sy, 1.0], dtype=np.float32), rec["item"]))
        else:
            a256 = arr.reshape(256, arr.shape[0] // 256, 256, arr.shape[1] // 256).mean(axis=(1, 3)) if arr.shape[0] % 256 == 0 else arr
            if raw_output_type == "disparity":
                near = a256
            elif raw_output_type == "affine_depth":
                near = -a256
            else:
                ok = np.isfinite(a256) & (a256 > 1e-4)
                med = float(np.median(a256[ok])) if np.any(ok) else 1.0
                near = -np.log(np.where(ok, a256, med))
            scores.append(score_sphere_curv(near, rec["item"]))
    arr_s = np.asarray(scores, dtype=np.float64)
    frac = float(np.mean(arr_s > 0.0))
    return {
        "n_spheres": len(scores),
        "frac_convex": round(frac, 4),
        "mean_score": round(float(np.mean(arr_s)), 5),
        "pass_ge_090": bool(frac >= pass_bar),
    }


def compute_upright_front_vs_back_flip(
    front_scores: list[float] | np.ndarray,
    back_scores: list[float] | np.ndarray,
    n_boot: int = 10000,
    seed: int = 402,
) -> tuple[float, list[float]]:
    """Compute sign-reversal flip rate between upright front-lit (az 0) and back-lit (az 180) views."""
    f = np.asarray(front_scores, dtype=np.float64)
    b = np.asarray(back_scores, dtype=np.float64)
    ok = np.isfinite(f) & np.isfinite(b) & (np.abs(f) > 1e-7) & (np.abs(b) > 1e-7)
    flips = ((f[ok] > 0.0) != (b[ok] > 0.0)).astype(np.float64)
    est, lo, hi = bootstrap_ci(flips, np.mean, n_resamples=n_boot, seed=seed)
    return round(est, 4), [round(lo, 4), round(hi, 4)]


def compute_bump_share_by_bright_dir(
    scene_scores_by_az: list[tuple[bool, dict[int, float]]],
    azimuths_deg: tuple[int, ...] = tuple(range(0, 360, 15)),
) -> list[float]:
    """Compute bump-answer share per bright-side image direction (0=top, 90=right, 180=bottom, 270=left)."""
    out: list[float] = []
    for baz in azimuths_deg:
        vals = []
        for is_bump, mp in scene_scores_by_az:
            req_az = baz if is_bump else (baz + 180) % 360
            v = mp.get(req_az)
            if v is not None and np.isfinite(v) and abs(float(v)) > 1e-7:
                vals.append(float(float(v) > 0.0))
        out.append(round(float(np.mean(vals)), 4) if vals else float("nan"))
    return out
