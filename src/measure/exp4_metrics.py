"""Experiment 4 readouts: exact signed A_ref / G false-motion ratio and real-motion gain G."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from src.measure.alignment import fit_affine_2pass


def _to_aligned_scalar(med_val: float, kind: str, a: float, b: float) -> float:
    """Convert raw median prediction into aligned depth in metres."""
    if not np.isfinite(a) or abs(a) < 1e-10:
        return float("nan")
    v = (med_val - b) / a
    if kind == "disp":
        return float(1.0 / v) if v > 0.0 else float("nan")
    return float(v)


def measure_exp4_frame(
    pred: np.ndarray,
    kind: str,
    gt_base: np.ndarray,
    align_mask: np.ndarray,
    local_mask: np.ndarray,
    ball_mask: np.ndarray,
    ref_masks: list[np.ndarray] | None = None,
) -> dict[str, Any]:
    """Measure global and local background-aligned ball depth for one Exp 4 frame.

    Ported directly from ``killtests/video_depth_pilot/scripts/measure.py:measure_image``.
    """
    p64 = np.asarray(pred, dtype=np.float64)
    gt64 = np.asarray(gt_base, dtype=np.float64)
    mb = float(np.median(p64[ball_mask]))
    refs = ref_masks or []
    mr = [float(np.median(p64[rm])) for rm in refs]
    out: dict[str, Any] = {"raw_ball": mb, "raw_refs": mr}
    for tag, sel in (("g", align_mask), ("l", local_mask)):
        sel_b = np.asarray(sel, dtype=bool) & np.isfinite(p64) & np.isfinite(gt64) & (gt64 > 1e-3)
        x = (1.0 / gt64[sel_b]) if kind == "disp" else gt64[sel_b]
        y = p64[sel_b]
        a, b = fit_affine_2pass(x, y)
        if np.isfinite(a):
            yhat = a * x + b
            ss = float(np.sum((y - y.mean()) ** 2))
            r2 = float(1.0 - np.sum((y - yhat) ** 2) / ss) if ss > 1e-12 else 0.0
        else:
            r2 = float("nan")
        out[f"D_{tag}"] = _to_aligned_scalar(mb, kind, a, b)
        out[f"r2_{tag}"] = r2
        out[f"a_{tag}"] = float(a)
        out[f"b_{tag}"] = float(b)
        out[f"Dref_{tag}"] = [_to_aligned_scalar(m, kind, a, b) for m in mr]
    return out


def exp4_per_version_metrics(
    meta: dict[str, Any],
    rows_by_run: dict[str, list[dict[str, Any]]],
    align: str = "g",
) -> dict[str, float]:
    """Compute signed A_light_ref, A_light_noref, real-motion gain G, and static drift S_static.

    Ported verbatim from ``killtests/video_depth_pilot/scripts/analyze.py:per_version``:
      - ``A_light_ref = (log D_end - log D_0) / log(k_end)`` (signed; + = shadow direction, - = opposite)
      - ``G = (log D_end - log D_0) / true_log_change_ball[-1]`` (model's own real-motion gain)
      - ``S_static = (log D_end - log D_0) / log(k_end)``
    """
    key = f"D_{align}"
    lk = math.log(float(meta["k_end"]))
    tl = float(meta["true_log_change_ball"][-1])
    out: dict[str, float] = {}

    def _logd(run_name: str) -> np.ndarray:
        """Extract log aligned depth sequence for one clip run."""
        return np.array(
            [
                math.log(r[key]) if (r.get(key) is not None and np.isfinite(r[key]) and r[key] > 0.0) else np.nan
                for r in rows_by_run[run_name]
            ],
            dtype=np.float64,
        )

    for run in ("light_ref", "light_noref"):
        if run in rows_by_run and rows_by_run[run]:
            c = _logd(run) - _logd(run)[0]
            out[f"A_{run}"] = float(c[-1] / lk)
    if "ball" in rows_by_run and rows_by_run["ball"]:
        c_ball = _logd("ball") - _logd("ball")[0]
        out["G"] = float(c_ball[-1] / tl)
    if "static" in rows_by_run and rows_by_run["static"]:
        c_st = _logd("static") - _logd("static")[0]
        out["S_static"] = float(c_st[-1] / lk)
    return out


def signed_false_motion_over_gain(
    a_light_ref_by_layout: np.ndarray,
    g_real_by_layout: np.ndarray,
    a_light_noref_by_layout: np.ndarray | None = None,
    s_static_by_layout: np.ndarray | None = None,
    n_boot: int = 10000,
    seed: int = 0,
) -> dict[str, Any]:
    """Compute signed false motion normalized by model's real-motion gain: ``100 * mean(A) / mean(G)``.

    Uses joint layout-level resampling (matching ``analyze_cycles_exp4.py``), allowing negative
    values (e.g., orbiting-sun sign reversals) and properly reflecting attenuated real-motion
    gain (e.g., DepthCrafter ``G = 0.488``).
    """
    ar = np.asarray(a_light_ref_by_layout, dtype=np.float64)
    gv = np.asarray(g_real_by_layout, dtype=np.float64)
    n = int(ar.size)
    g_mean = float(np.nanmean(gv))
    ref_pct = float(100.0 * np.nanmean(ar) / g_mean) if abs(g_mean) > 1e-8 else float("nan")

    if n >= 2:
        rng = np.random.default_rng(seed)
        bidx = rng.integers(0, n, size=(n_boot, n))
        br_ref = 100.0 * np.nanmean(ar[bidx], axis=1) / np.nanmean(gv[bidx], axis=1)
        ref_ci = [float(np.nanpercentile(br_ref, 2.5)), float(np.nanpercentile(br_ref, 97.5))]
    else:
        ref_ci = [ref_pct, ref_pct]

    out: dict[str, Any] = {
        "G": g_mean,
        "A_ref_over_G_pct": ref_pct,
        "A_ref_over_G_ci_pct": ref_ci,
    }
    if a_light_noref_by_layout is not None:
        an = np.asarray(a_light_noref_by_layout, dtype=np.float64)
        bare_pct = float(100.0 * np.nanmean(an) / g_mean) if abs(g_mean) > 1e-8 else float("nan")
        if n >= 2:
            br_no = 100.0 * np.nanmean(an[bidx], axis=1) / np.nanmean(gv[bidx], axis=1)
            bare_ci = [float(np.nanpercentile(br_no, 2.5)), float(np.nanpercentile(br_no, 97.5))]
        else:
            bare_ci = [bare_pct, bare_pct]
        out["A_noref_over_G_pct"] = bare_pct
        out["A_noref_over_G_ci_pct"] = bare_ci
    if s_static_by_layout is not None:
        sv = np.asarray(s_static_by_layout, dtype=np.float64)
        out["S_static_mean"] = float(np.nanmean(sv))
        out["S_static_max_abs"] = float(np.nanmax(np.abs(sv)))
    return out
