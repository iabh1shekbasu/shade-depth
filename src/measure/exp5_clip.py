"""Clip-wide range measurement from the original factorial experiment."""
import numpy as np

def fit_affine_2pass(x: np.ndarray, y: np.ndarray):
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    if len(x) < 20:
        return np.nan, np.nan, np.nan
    def ls(u, v):
        um, vm = u.mean(), v.mean()
        du = u - um
        den = float(np.dot(du, du))
        if den < 1e-12:
            return np.nan, np.nan
        a = float(np.dot(du, v - vm) / den)
        return a, float(vm - a * um)
    a, b = ls(x, y)
    r = np.abs(y - (a * x + b))
    keep = r <= np.quantile(r, 0.95)
    a, b = ls(x[keep], y[keep])
    yh = a * x[keep] + b
    yy = y[keep]
    ss = float(np.sum((yy - yy.mean()) ** 2))
    r2 = float(1.0 - np.sum((yy - yh) ** 2) / ss) if ss > 1e-12 else np.nan
    return a, b, r2


def measure_clip(preds_raw: list[np.ndarray], kind: str, depth_bg: np.ndarray,
                 align_mask: np.ndarray, ball_masks: list[np.ndarray], cam: dict) -> dict:
    """Per-clip background affine + raw metric meters for depth/metric models.
    CRITICAL:
      - kind == 'disp': fit 2-pass OLS in DISPARITY space: raw = a * (1/Z_bg) + b -> z = 1 / ((mm - b) / a).
      - kind == 'depth': fit 2-pass OLS directly in LINEAR DEPTH space: raw = a * Z_bg + b -> z = (mm - b) / a.
        (Never invert affine_depth [0, 1] models like Marigold where near-zero pixels explode 1/raw!)
    """
    FX, cx, cy = float(cam['FX']), float(cam['cx']), float(cam['cy'])
    Z_al, R_al, R_raw_m = [], [], []

    if kind == 'disp':
        preds_d = [p.astype(np.float64) for p in preds_raw]
        x = np.concatenate([1.0 / depth_bg[align_mask]] * len(preds_d))
        y = np.concatenate([p[align_mask] for p in preds_d])
        a, b, r2 = fit_affine_2pass(x, y)
        for p_d, bm in zip(preds_d, ball_masks):
            vals = p_d[bm]; vals = vals[np.isfinite(vals)]
            mm = float(np.median(vals)) if len(vals) else float('nan')
            inv = (mm - b) / a if (np.isfinite(a) and abs(a) > 1e-12) else float('nan')
            z = float(1.0 / inv) if (np.isfinite(inv) and inv > 0) else float('nan')
            ys, xs = np.nonzero(bm)
            u = float(xs.mean() + 0.5) if len(xs) else cx
            v = float(ys.mean() + 0.5) if len(ys) else cy
            ray_scale = float(np.sqrt(((u - cx) / FX) ** 2 + ((v - cy) / FX) ** 2 + 1.0))
            Z_al.append(z)
            R_al.append(float(z * ray_scale))
            R_raw_m.append(float('nan'))
    else:
        # Guard masked-zero pixels for metric models (e.g., MoGe-2 sets sky/invalid pixels to 0),
        # while preserving exact 0.0 values for [0, 1] affine depth models (e.g., Marigold).
        preds_z = []
        for p in preds_raw:
            a_p = p.astype(np.float64)
            is_unit = np.nanmax(a_p) <= 1.05 and np.nanmin(a_p) >= -0.05
            if is_unit:
                preds_z.append(np.where(np.isfinite(a_p), a_p, np.nan))
            else:
                preds_z.append(np.where(np.isfinite(a_p) & (a_p > 1e-5), a_p, np.nan))
        x = np.concatenate([depth_bg[align_mask]] * len(preds_z))
        y = np.concatenate([p[align_mask] for p in preds_z])
        a, b, r2 = fit_affine_2pass(x, y)
        for p_z, bm in zip(preds_z, ball_masks):
            vals = p_z[bm]; vals = vals[np.isfinite(vals)]
            mm = float(np.median(vals)) if len(vals) else float('nan')
            z = float((mm - b) / a) if (np.isfinite(a) and abs(a) > 1e-12) else float('nan')
            ys, xs = np.nonzero(bm)
            u = float(xs.mean() + 0.5) if len(xs) else cx
            v = float(ys.mean() + 0.5) if len(ys) else cy
            ray_scale = float(np.sqrt(((u - cx) / FX) ** 2 + ((v - cy) / FX) ** 2 + 1.0))
            Z_al.append(z)
            R_al.append(float(z * ray_scale))
            R_raw_m.append(float(mm * ray_scale))

    dr_signed = float(R_al[-1] - R_al[0]) if (np.isfinite(R_al[0]) and np.isfinite(R_al[-1])) else float('nan')
    dlog_signed = float(np.log(R_al[-1] / R_al[0])) if (np.isfinite(R_al[0]) and np.isfinite(R_al[-1]) and R_al[0] > 0 and R_al[-1] > 0) else float('nan')
    dr_raw_m = float(R_raw_m[-1] - R_raw_m[0]) if (kind == 'depth' and np.isfinite(R_raw_m[0]) and np.isfinite(R_raw_m[-1])) else float('nan')
    return dict(
        a=a, b=b, r2=r2, z=Z_al, range=R_al, range_raw_m=R_raw_m,
        delta_range=dr_signed, delta_log_range=dlog_signed, delta_range_raw_m=dr_raw_m,
    )
