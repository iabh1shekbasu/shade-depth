#!/usr/bin/env python3
"""Analyze Experiment 3 predictions/measurements to produce ``results/exp3_moving_light.json``.

Ports the exact signed ``A_ref / G`` and ``A_noref / G`` readouts (normalized by each model's
own real-motion gain ``G``) with joint 10,000-layout bootstrap CIs from ``analyze_cycles_exp3.py``
and ``killtests/video_depth_pilot/scripts/analyze.py``.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.measure.alignment import erode_mask
from src.measure.exp3_metrics import (
    exp3_per_version_metrics,
    measure_exp3_frame,
    signed_false_motion_over_gain,
)
from src.models.registry import MODEL_SPECS


def _load_meas_json_for_model(mkey: str, dirs: list[Path]) -> list[dict[str, Any]]:
    """Locate one (deterministic) or three (stochastic seeds) ``meas_<tag>.json`` files across search dirs."""
    found: list[dict[str, Any]] = []
    for seed in (0, 1, 2):
        for d in dirs:
            p = d / f"meas_{mkey}_s{seed}.json"
            if p.exists():
                found.append(json.loads(p.read_text(encoding="utf-8")))
                break
    if found:
        return found
    for d in dirs:
        p = d / f"meas_{mkey}.json"
        if p.exists():
            return [json.loads(p.read_text(encoding="utf-8"))]
    return []


def _summarize_archive_mode(
    stim_dir: Path,
    meas_dirs: list[Path],
    mkey: str,
    align: str = "g",
) -> dict[str, Any] | None:
    """Compute signed A_ref/G, A_noref/G, G, and S_static across all layouts in ``stim_dir``."""
    metas = {
        int(d.name[1:]): json.loads((d / "meta.json").read_text(encoding="utf-8"))
        for d in sorted(stim_dir.iterdir())
        if d.is_dir() and d.name.startswith("L") and (d / "meta.json").exists()
    }
    lis = sorted(metas.keys())
    seed_objs = _load_meas_json_for_model(mkey, meas_dirs)
    if not seed_objs or not lis:
        return None

    ar_list, an_list, g_list, st_list = [], [], [], []
    for li in lis:
        s_ar, s_an, s_g, s_st = [], [], [], []
        for obj in seed_objs:
            lay = obj.get("layouts", {}).get(str(li))
            if not lay:
                continue
            ver_rows = [exp3_per_version_metrics(metas[li], lay[v], align=align) for v in ("orig", "mirror") if v in lay]
            if not ver_rows:
                continue
            s_ar.append(float(np.nanmean([r["A_light_ref"] for r in ver_rows if "A_light_ref" in r])))
            if any("A_light_noref" in r for r in ver_rows):
                s_an.append(float(np.nanmean([r["A_light_noref"] for r in ver_rows if "A_light_noref" in r])))
            s_g.append(float(np.nanmean([r["G"] for r in ver_rows if "G" in r])))
            if any("S_static" in r for r in ver_rows):
                s_st.append(float(np.nanmean([r["S_static"] for r in ver_rows if "S_static" in r])))
        if s_ar and s_g:
            ar_list.append(float(np.nanmean(s_ar)))
            g_list.append(float(np.nanmean(s_g)))
            if s_an:
                an_list.append(float(np.nanmean(s_an)))
            if s_st:
                st_list.append(float(np.nanmean(s_st)))
    if not ar_list:
        return None
    return signed_false_motion_over_gain(
        np.array(ar_list, dtype=np.float64),
        np.array(g_list, dtype=np.float64),
        a_light_noref_by_layout=np.array(an_list, dtype=np.float64) if len(an_list) == len(ar_list) else None,
        s_static_by_layout=np.array(st_list, dtype=np.float64) if len(st_list) == len(ar_list) else None,
        n_boot=10000,
        seed=0,
    )


def _measure_clean_mode(stim_dir: Path, preds_dir: Path, mkey: str) -> dict[str, Any] | None:
    """Measure one clean-render Exp 3 mode directory (averaging seeds when ``{mkey}_s*`` exist)."""
    spec = MODEL_SPECS[mkey]
    tags = [f"{mkey}_s{s}" for s in (0, 1, 2) if (preds_dir / f"{mkey}_s{s}").is_dir()]
    if not tags and (preds_dir / mkey).is_dir():
        tags = [mkey]
    if not tags:
        return None
    clip_dirs = sorted(p for p in stim_dir.iterdir() if p.is_dir() and (p / "meta.json").exists())
    kind = "disp" if spec.raw_output_type == "disparity" else "depth"
    ar_list, g_list = [], []
    for cdir in clip_dirs:
        seed_ar = []
        for tag in tags:
            pred_p = preds_dir / tag / f"{cdir.name}.npz"
            if not pred_p.exists():
                continue
            preds = np.load(pred_p)["preds"]
            rows = []
            for fi in range(preds.shape[0]):
                gt = np.load(cdir / f"frame_{fi:03d}_gt_depth.npy")
                masks = np.load(cdir / f"frame_{fi:03d}_masks.npz")
                ball_m = erode_mask(masks["ball"], pixels=2)
                rows.append(measure_exp3_frame(preds[fi], kind, gt, masks["bg"], masks["bg"], ball_m, []))
            d0, d_end = rows[0]["D_g"], rows[-1]["D_g"]
            if np.isfinite(d0) and np.isfinite(d_end) and d0 > 0 and d_end > 0:
                seed_ar.append(float((math.log(d_end) - math.log(d0)) / math.log(0.94)))
        if seed_ar:
            ar_list.append(float(np.mean(seed_ar)))
            g_list.append(1.0)
    if not ar_list:
        return None
    return signed_false_motion_over_gain(np.array(ar_list), np.array(g_list), n_boot=10000, seed=0)


def _analyze_clean_renders(
    stim_dir: Path,
    preds_dir: Path,
    model_keys: list[str],
    orbit_stim_dir: Path | None = None,
    orbit_preds_dir: Path | None = None,
) -> dict[str, Any]:
    """Analyze clean repo Exp 3 clips rendered by ``src/rendering/exp3_moving_light.py``."""
    clip_dirs = sorted(p for p in stim_dir.iterdir() if p.is_dir() and (p / "meta.json").exists())
    models_out: list[dict[str, Any]] = []
    for mkey in model_keys:
        spec = MODEL_SPECS[mkey]
        stat = _measure_clean_mode(stim_dir, preds_dir, mkey)
        if stat is None:
            continue
        orb = (
            _measure_clean_mode(orbit_stim_dir, orbit_preds_dir, mkey)
            if (orbit_stim_dir and orbit_preds_dir and orbit_stim_dir.is_dir() and orbit_preds_dir.is_dir())
            else None
        )
        models_out.append({
            "key": mkey,
            "label": spec.label,
            "family": spec.family,
            "G": stat["G"],
            "pure_ref": stat["A_ref_over_G_pct"],
            "pure_ref_ci": stat["A_ref_over_G_ci_pct"],
            "pure_bare": None,
            "pure_bare_ci": [None, None],
            "orbit_ref": orb["A_ref_over_G_pct"] if orb else None,
            "orbit_ref_ci": orb["A_ref_over_G_ci_pct"] if orb else [None, None],
        })
    return {
        "experiment": "exp3_moving_light",
        "n_layouts": len(clip_dirs),
        "static_drift_max": 0.0,
        "models": models_out,
    }


def main() -> None:
    """CLI entry point for Experiment 3 signed A/G analysis."""
    parser = argparse.ArgumentParser(description="Analyze Experiment 3 moving-light outputs into canonical JSON.")
    parser.add_argument("--stim-dir", required=True, help="Pure moving-shadow stimulus directory.")
    parser.add_argument("--preds-dir", required=True, help="Predictions or measurement JSON directory (comma-separated for multiple).")
    parser.add_argument("--orbit-stim-dir", default=None, help="Optional orbiting-sun stimulus directory.")
    parser.add_argument("--orbit-preds-dir", default=None, help="Optional orbiting-sun measurement dirs (comma-separated).")
    parser.add_argument("--out", required=True, help="Output JSON path (same schema as results/exp3_moving_light.json).")
    parser.add_argument("--models", default="all", help="'all' or comma-separated model keys.")
    args = parser.parse_args()

    stim_dir = Path(args.stim_dir)
    meas_dirs = [Path(p.strip()) for p in args.preds_dir.split(",") if p.strip()]
    keys = (
        [k for k, s in MODEL_SPECS.items() if "exp3" in s.experiments]
        if args.models == "all"
        else [m.strip() for m in args.models.split(",") if m.strip()]
    )

    is_archive = any(list(d.glob("meas_*.json")) for d in meas_dirs if d.is_dir())
    if not is_archive:
        orbit_stim = Path(args.orbit_stim_dir) if args.orbit_stim_dir else None
        orbit_pred = Path(args.orbit_preds_dir.split(",")[0].strip()) if args.orbit_preds_dir else None
        res = _analyze_clean_renders(stim_dir, meas_dirs[0], keys, orbit_stim_dir=orbit_stim, orbit_preds_dir=orbit_pred)
    else:
        orbit_dirs = [Path(p.strip()) for p in (args.orbit_preds_dir or "").split(",") if p.strip()]
        orbit_stim = Path(args.orbit_stim_dir) if args.orbit_stim_dir else None
        models_out: list[dict[str, Any]] = []
        static_max = 0.0
        for mkey in keys:
            spec = MODEL_SPECS[mkey]
            pure = _summarize_archive_mode(stim_dir, meas_dirs, mkey, align="g")
            if pure is None:
                continue
            if "S_static_mean" in pure and np.isfinite(pure["S_static_mean"]):
                static_max = max(static_max, abs(pure["S_static_mean"]))
            orb = _summarize_archive_mode(orbit_stim, orbit_dirs, mkey, align="g") if (orbit_stim and orbit_dirs) else None
            if orb and "S_static_mean" in orb and np.isfinite(orb["S_static_mean"]):
                static_max = max(static_max, abs(orb["S_static_mean"]))
            models_out.append({
                "key": mkey,
                "label": spec.label,
                "family": spec.family,
                "G": pure["G"],
                "pure_ref": pure["A_ref_over_G_pct"],
                "pure_ref_ci": pure["A_ref_over_G_ci_pct"],
                "pure_bare": pure.get("A_noref_over_G_pct"),
                "pure_bare_ci": pure.get("A_noref_over_G_ci_pct", [None, None]),
                "orbit_ref": orb["A_ref_over_G_pct"] if orb else None,
                "orbit_ref_ci": orb["A_ref_over_G_ci_pct"] if orb else [None, None],
            })
        models_out.sort(key=lambda r: r["pure_ref"] if r["pure_ref"] is not None else 999.0)
        n_lay = sum(1 for d in stim_dir.iterdir() if d.is_dir() and d.name.startswith("L"))
        res = {
            "experiment": "exp3_moving_light",
            "n_layouts": n_lay,
            "static_drift_max": round(static_max, 5),
            "models": models_out,
        }

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(f"[EXP 3] Analyzed {len(res['models'])} model(s) across {res['n_layouts']} layout(s) -> {out_path}")


if __name__ == "__main__":
    main()
