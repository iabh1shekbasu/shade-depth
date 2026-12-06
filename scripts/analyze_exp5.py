#!/usr/bin/env python3
"""Analyze Experiment 5 predictions/measurements to produce ``results/exp5_shadow_vs_size_factorial.json``.

Ports the exact 2x2 factorial contrast decomposition, across-world permutation ANOVA
(``perm_test_worlds_omnibus``), and Holm-Bonferroni correction across models (12/14 significant)
from ``exp2b_factorial/analyze_exp2b.py``.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.measure.alignment import align_depth_map, erode_mask, masked_median
from src.measure.exp5_metrics import WORLD_ORDER, analyze_exp5_world_heterogeneity, holm_across_models
from src.models.registry import MODEL_SPECS


def _load_archive_layout_table(tag: str, model_key: str, meas_root: Path) -> dict[str, list[dict[str, Any]]]:
    """Load per-layout normalized ``dz(v, lam) = mean_mir(r15 - r0) / G`` from per-layout JSONs."""
    spec = MODEL_SPECS[model_key]
    is_metric = spec.raw_output_type == "metric_depth"
    val_key = "delta_range_raw_m" if is_metric else "delta_range"

    linz_dir = meas_root / "meas_linz" / tag
    raw_dir = meas_root / "meas" / tag
    clean_v0_dir = meas_root / "meas_v0_clean" / tag
    use_clean_v0 = clean_v0_dir.is_dir() and len(list(clean_v0_dir.glob("E*_L*.json"))) >= 1

    if (not is_metric) and spec.raw_output_type in ("depth", "affine_depth") and linz_dir.is_dir() and list(linz_dir.glob("E*_L*.json")):
        mdir = linz_dir
    else:
        mdir = raw_dir
    if not mdir.is_dir():
        return {}

    by_env: dict[str, list[dict[str, Any]]] = {e: [] for e in WORLD_ORDER}
    for fp in sorted(mdir.glob("E*_L*.json")):
        d = json.loads(fp.read_text(encoding="utf-8"))
        env = d["meta"]["env"]
        clips = dict(d["clips"])
        if use_clean_v0:
            v0_fp = clean_v0_dir / fp.name
            if v0_fp.exists():
                v0_clips = json.loads(v0_fp.read_text(encoding="utf-8")).get("clips", {})
                for ck, cv in v0_clips.items():
                    if cv.get("kind") != "cal_real" and float(cv.get("v", -1.0)) == 0.0:
                        clips[ck] = cv
        cal_drs = [c[val_key] for c in clips.values() if c["kind"] == "cal_real" and np.isfinite(c.get(val_key, float("nan")))]
        if not cal_drs:
            continue
        gain_g = float(np.mean(cal_drs))
        if gain_g < 0.05:
            continue
        cell_raw: dict[tuple[float, float], list[float]] = {}
        for c in clips.values():
            if c["kind"] != "factorial":
                continue
            key = (round(float(c["v"]), 2), round(float(c["lam"]), 2))
            v_dr = c.get(val_key, float("nan"))
            if np.isfinite(v_dr):
                cell_raw.setdefault(key, []).append(float(v_dr))
        dz = {k: float(np.mean(vs)) / gain_g for k, vs in cell_raw.items()}
        by_env.setdefault(env, []).append({"env": env, "layout": int(d["meta"]["layout"]), "G": gain_g, "dz": dz})
    return by_env


def _average_seed_tables(tables: list[dict[str, list[dict[str, Any]]]]) -> dict[str, list[dict[str, Any]]]:
    """Average per-layout ``dz`` dictionaries across seeds for stochastic models before bootstrapping."""
    if len(tables) == 1:
        return tables[0]
    merged: dict[str, list[dict[str, Any]]] = {e: [] for e in WORLD_ORDER}
    for env in WORLD_ORDER:
        by_li: dict[int, list[dict[str, Any]]] = {}
        for tbl in tables:
            for row in tbl.get(env, []):
                by_li.setdefault(int(row["layout"]), []).append(row)
        for li in sorted(by_li):
            rows = by_li[li]
            all_keys = set.intersection(*(set(r["dz"].keys()) for r in rows))
            avg_dz = {k: float(np.mean([r["dz"][k] for r in rows])) for k in all_keys}
            merged[env].append({"env": env, "layout": li, "G": float(np.mean([r["G"] for r in rows])), "dz": avg_dz})
    return merged


def _load_clean_clip_table(model_key: str, stim_dir: Path, preds_dir: Path) -> dict[str, list[dict[str, Any]]]:
    """Measure clip delta-depth from fresh repo renders (`src/rendering/exp5_worlds.py` + `scripts/infer.py`)."""
    spec = MODEL_SPECS[model_key]
    tags = [f"{model_key}_s{s}" for s in (0, 1, 2) if (preds_dir / f"{model_key}_s{s}").is_dir()]
    if not tags and (preds_dir / model_key).is_dir():
        tags = [model_key]
    if not tags:
        return {}
    by_world: dict[str, dict[tuple[float, float], float]] = {}
    for cdir in sorted(p for p in stim_dir.iterdir() if p.is_dir() and (p / "meta.json").exists()):
        meta = json.loads((cdir / "meta.json").read_text(encoding="utf-8"))
        world_short = str(meta["world"]).split("_", 1)[0]
        seed_dzs = []
        for tag in tags:
            pred_p = preds_dir / tag / f"{cdir.name}.npz"
            if not pred_p.exists():
                continue
            preds = np.load(pred_p)["preds"]
            zs = []
            for fi in range(preds.shape[0]):
                gt = np.load(cdir / f"frame_{fi:03d}_gt_depth.npy")
                masks = np.load(cdir / f"frame_{fi:03d}_masks.npz")
                z_al = align_depth_map(preds[fi], spec.raw_output_type, gt, masks["bg"], force_align=(spec.raw_output_type != "metric_depth"))
                zs.append(masked_median(z_al, erode_mask(masks["ball"], pixels=2)))
            if len(zs) >= 2 and np.isfinite(zs[0]) and np.isfinite(zs[-1]):
                seed_dzs.append(float(zs[-1] - zs[0]))
        if not seed_dzs:
            continue
        key = (round(float(meta["shadow_v"]), 2), round(float(meta["size_lam"]), 2))
        by_world.setdefault(world_short, {})[key] = float(np.mean(seed_dzs))
    return {w: [{"env": w, "layout": 0, "G": 1.0, "dz": dz_map}] for w, dz_map in by_world.items()}


def main() -> None:
    """CLI entry point for Experiment 5 factorial and cross-world Holm analysis."""
    parser = argparse.ArgumentParser(description="Analyze Experiment 5 predictions/measurements into canonical results JSON.")
    parser.add_argument("--stim-dir", default=None, help="Stimulus directory (for fresh repo renders).")
    parser.add_argument("--preds-dir", required=True, help="Predictions directory or measurement root containing meas/.")
    parser.add_argument("--out", required=True, help="Output JSON path (same schema as results/exp5_shadow_vs_size_factorial.json).")
    parser.add_argument("--models", default="all", help="'all' or comma-separated model keys.")
    parser.add_argument("--n-perm", type=int, default=10000, help="Permutations for across-world omnibus ANOVA.")
    args = parser.parse_args()

    preds_dir = Path(args.preds_dir)
    keys = (
        [k for k, s in MODEL_SPECS.items() if "exp5" in s.experiments]
        if args.models == "all"
        else [m.strip() for m in args.models.split(",") if m.strip()]
    )
    is_archive_meas = (preds_dir / "meas").is_dir()

    raw_records: list[dict[str, Any]] = []
    max_layouts = 0
    worlds_seen: set[str] = set()

    for mkey in keys:
        spec = MODEL_SPECS[mkey]
        if is_archive_meas:
            meas_sub = preds_dir / "meas"
            tags = [f"{mkey}_s{s}" for s in (0, 1, 2) if (meas_sub / f"{mkey}_s{s}").is_dir()]
            if not tags and (meas_sub / mkey).is_dir():
                tags = [mkey]
            if not tags:
                continue
            tables = [_load_archive_layout_table(t, mkey, preds_dir) for t in tags]
            tables = [t for t in tables if any(t.values())]
            if not tables:
                continue
            by_env = _average_seed_tables(tables)
        else:
            if not args.stim_dir:
                raise ValueError("--stim-dir is required when analyzing raw clip predictions.")
            by_env = _load_clean_clip_table(mkey, Path(args.stim_dir), preds_dir)
            if not by_env:
                continue

        for w, rows in by_env.items():
            if rows:
                worlds_seen.add(w)
        core = analyze_exp5_world_heterogeneity(by_env, v_hi=1.0, lam_hi=1.0, n_perm=args.n_perm, seed_off=10)
        pooled = core["pooled"]
        max_layouts = max(max_layouts, int(pooled["n"]))
        raw_records.append({
            "model": mkey,
            "label": spec.label,
            "family": spec.family,
            "n_layouts": int(pooled["n"]),
            "b0": pooled["b0"],
            "bA": pooled["bA"],
            "bA_ci": pooled["bA_ci"],
            "bB": pooled["bB"],
            "bB_ci": pooled["bB_ci"],
            "bAB": pooled["bAB"],
            "bAB_ci": pooled["bAB_ci"],
            "world_tests": core["world_tests"],
            "by_world_bA": {e: core["per_world"][e]["bA"] for e in WORLD_ORDER if e in core["per_world"]},
        })

    if not raw_records or not max_layouts:
        raise ValueError("No complete factorial layout passed the real-motion calibration check.")
    holm_across_models(raw_records, coef_names=("bA", "bB", "bAB"), alpha=0.05)
    models_out = []
    for r in raw_records:
        models_out.append({
            "model": r["model"],
            "label": r["label"],
            "family": r["family"],
            "n_layouts": r["n_layouts"],
            "b0": r["b0"],
            "bA": r["bA"],
            "bA_ci": r["bA_ci"],
            "bB": r["bB"],
            "bB_ci": r["bB_ci"],
            "bAB": r["bAB"],
            "bAB_ci": r["bAB_ci"],
            "holm_p_bA": r["holm_p_bA"],
            "holm_sig_bA": r["holm_sig_bA"],
            "holm_p_bB": r["holm_p_bB"],
            "holm_sig_bB": r["holm_sig_bB"],
            "holm_p_bAB": r["holm_p_bAB"],
            "holm_sig_bAB": r["holm_sig_bAB"],
            "by_world_bA": r["by_world_bA"],
        })

    n_holm_sig = sum(1 for m in models_out if m["holm_sig_bA"])
    out_obj = {
        "experiment": "exp5_shadow_vs_size_factorial",
        "hypothesis": "H3",
        "n_layouts": max_layouts,
        "n_worlds": len(worlds_seen) or 4,
        "holm_bA_sig": n_holm_sig,
        "models": models_out,
        "threshold_bias_diagnostic": [],
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out_obj, indent=2), encoding="utf-8")
    print(f"[EXP 5] Analyzed {len(models_out)} model(s), n_layouts={max_layouts}, Holm sig bA={n_holm_sig}/{len(models_out)} -> {out_path}")


if __name__ == "__main__":
    main()
