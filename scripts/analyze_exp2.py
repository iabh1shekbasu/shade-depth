#!/usr/bin/env python3
"""Analyze Experiment 2 corridor predictions (shadow off vs shadow on, Brunswik and Thouless ratios)."""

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

from src.measure.exp2_metrics import brunswik_ratio, measure_corridor_pair, thouless_ratio
from src.models.registry import MODEL_SPECS


def _analyze_archive_corridors(stim_dir: Path, preds_dir: Path, model_keys: list[str]) -> tuple[list[dict[str, Any]], float]:
    """Analyze 4-corridor subdirectories (``<corridor>/meta.json`` + ``gt_and_masks.npz``)."""
    scenes = sorted(p for p in stim_dir.iterdir() if p.is_dir() and (p / "gt_and_masks.npz").exists())
    r_gt_vals = [float(json.loads((s / "meta.json").read_text(encoding="utf-8"))["R_GT_emmert"]) for s in scenes]
    r_gt = float(np.mean(r_gt_vals)) if r_gt_vals else 1.901
    corridors_out: list[dict[str, Any]] = []
    for mkey in model_keys:
        spec = MODEL_SPECS[mkey]
        npz_p = preds_dir / mkey / "corridors.npz"
        if not npz_p.exists():
            continue
        zp = np.load(npz_p)
        r_off_list, r_on_list = [], []
        for sdir in scenes:
            k_off, k_on = f"{sdir.name}__noshadow", f"{sdir.name}__shadow"
            if k_off not in zp.files or k_on not in zp.files:
                continue
            gt = np.load(sdir / "gt_and_masks.npz")
            gt_z = gt["gt_z_empty"] if "gt_z_empty" in gt.files else gt["gt_z"]
            pair = measure_corridor_pair(
                zp[k_off], zp[k_on], gt["mask_near"] > 0, gt["mask_far"] > 0, spec.raw_output_type, gt_z_empty=gt_z, r_gt=r_gt
            )
            r_off_list.append(pair["R_shadow_off"])
            r_on_list.append(pair["R_shadow_on"])
        mode = "raw_metric" if spec.raw_output_type == "metric_depth" else "bg_aligned_relative"
        r_off = float(np.nanmean(r_off_list)) if r_off_list else float("nan")
        r_on = float(np.nanmean(r_on_list)) if r_on_list else float("nan")
        corridors_out.append({
            "model": mkey,
            "label": spec.label,
            "mode": mode,
            "shadow_off_R": round(r_off, 4) if np.isfinite(r_off) else None,
            "shadow_on_R": round(r_on, 4) if np.isfinite(r_on) else None,
            "pct_of_truth_shadow_off": round(brunswik_ratio(r_off, r_gt) * 100.0, 2) if np.isfinite(r_off) else None,
            "pct_of_truth_shadow_on": round(brunswik_ratio(r_on, r_gt) * 100.0, 2) if np.isfinite(r_on) else None,
            "thouless_shadow_off": round(thouless_ratio(r_off, r_gt), 4) if np.isfinite(r_off) else None,
            "thouless_shadow_on": round(thouless_ratio(r_on, r_gt), 4) if np.isfinite(r_on) else None,
        })
    return corridors_out, round(r_gt, 4)


def main() -> None:
    """CLI entry point for Experiment 2 calibrated corridor analysis."""
    parser = argparse.ArgumentParser(description="Analyze Experiment 2 corridor predictions into canonical JSON.")
    parser.add_argument("--stim-dir", required=True, help="Experiment 2 stimulus directory.")
    parser.add_argument("--preds-dir", required=True, help="Predictions directory produced by scripts/infer.py.")
    parser.add_argument("--out", required=True, help="Output JSON path (same schema as results/exp2_corridors_final.json).")
    parser.add_argument("--models", default="all", help="'all' or comma-separated model keys.")
    args = parser.parse_args()

    stim_dir = Path(args.stim_dir)
    preds_dir = Path(args.preds_dir)
    keys = (
        [k for k, s in MODEL_SPECS.items() if "exp2" in s.experiments]
        if args.models == "all"
        else [m.strip() for m in args.models.split(",") if m.strip()]
    )

    is_archive = any(d.is_dir() and (d / "gt_and_masks.npz").exists() for d in stim_dir.iterdir())
    if is_archive:
        corridors_out, r_gt = _analyze_archive_corridors(stim_dir, preds_dir, keys)
        n_corr = sum(1 for d in stim_dir.iterdir() if d.is_dir() and (d / "gt_and_masks.npz").exists())
    else:
        metas = sorted(stim_dir.glob("*_meta.json"))
        by_corr: dict[int, dict[str, tuple[str, dict[str, Any]]]] = {}
        r_gt_vals = []
        for mp in metas:
            meta = json.loads(mp.read_text(encoding="utf-8"))
            stem = mp.name[: -len("_meta.json")]
            cidx = int(meta.get("corridor_idx", 0))
            tag = "shadow_on" if meta.get("contact_shadow", True) else "shadow_off"
            by_corr.setdefault(cidx, {})[tag] = (stem, meta)
            if "r_gt" in meta:
                r_gt_vals.append(float(meta["r_gt"]))
        r_gt = round(float(np.mean(r_gt_vals)), 4) if r_gt_vals else 1.901
        corridors_out = []
        for mkey in keys:
            spec = MODEL_SPECS[mkey]
            npz_p = preds_dir / mkey / "corridors.npz"
            if not npz_p.exists():
                continue
            zp = np.load(npz_p)
            r_off_list, r_on_list = [], []
            for cidx in sorted(by_corr):
                entry = by_corr[cidx]
                if "shadow_off" in entry and "shadow_on" in entry:
                    s_off, _ = entry["shadow_off"]
                    s_on, _ = entry["shadow_on"]
                    if s_off in zp.files and s_on in zp.files:
                        gt = np.load(stim_dir / f"{s_on}_gt_depth.npy")
                        masks = np.load(stim_dir / f"{s_on}_masks.npz")
                        pair = measure_corridor_pair(
                            zp[s_off], zp[s_on], masks["near"], masks["far"], spec.raw_output_type, gt_z_empty=gt, r_gt=r_gt
                        )
                        r_off_list.append(pair["R_shadow_off"])
                        r_on_list.append(pair["R_shadow_on"])
                elif "shadow_on" in entry:
                    s_on, _ = entry["shadow_on"]
                    if s_on in zp.files:
                        gt = np.load(stim_dir / f"{s_on}_gt_depth.npy")
                        masks = np.load(stim_dir / f"{s_on}_masks.npz")
                        pair = measure_corridor_pair(
                            zp[s_on], zp[s_on], masks["near"], masks["far"], spec.raw_output_type, gt_z_empty=gt, r_gt=r_gt
                        )
                        r_on_list.append(pair["R_shadow_on"])
            mode = "raw_metric" if spec.raw_output_type == "metric_depth" else "bg_aligned_relative"
            r_off = float(np.nanmean(r_off_list)) if r_off_list else float("nan")
            r_on = float(np.nanmean(r_on_list)) if r_on_list else float("nan")
            corridors_out.append({
                "model": mkey,
                "label": spec.label,
                "mode": mode,
                "shadow_off_R": round(r_off, 4) if np.isfinite(r_off) else None,
                "shadow_on_R": round(r_on, 4) if np.isfinite(r_on) else None,
                "pct_of_truth_shadow_off": round(brunswik_ratio(r_off, r_gt) * 100.0, 2) if np.isfinite(r_off) else None,
                "pct_of_truth_shadow_on": round(brunswik_ratio(r_on, r_gt) * 100.0, 2) if np.isfinite(r_on) else None,
                "thouless_shadow_off": round(thouless_ratio(r_off, r_gt), 4) if np.isfinite(r_off) else None,
                "thouless_shadow_on": round(thouless_ratio(r_on, r_gt), 4) if np.isfinite(r_on) else None,
            })
        n_corr = len(by_corr)

    out_obj = {
        "experiment": "exp2_corridors",
        "hypothesis": "H1",
        "n_corridors": n_corr,
        "conditions": ["shadow_off", "shadow_on"],
        "R_GT": r_gt,
        "corridors": corridors_out,
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out_obj, indent=2), encoding="utf-8")
    print(f"[EXP 2] Analyzed {len(corridors_out)} model(s) across {n_corr} corridor(s) -> {out_path}")


if __name__ == "__main__":
    main()
