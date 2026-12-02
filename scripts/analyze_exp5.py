#!/usr/bin/env python3
"""Analyze Experiment 5 corridor predictions to produce ``results/exp5_corridors_and_ladder.json``."""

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

from src.measure.exp5_metrics import measure_corridor_pair
from src.models.registry import MODEL_SPECS


def _analyze_archive_corridors(stim_dir: Path, preds_dir: Path, model_keys: list[str]) -> tuple[list[dict[str, Any]], float]:
    """Analyze 4-corridor subdirectories (``<corridor>/meta.json`` + ``gt_and_masks.npz``)."""
    scenes = sorted(p for p in stim_dir.iterdir() if p.is_dir() and (p / "gt_and_masks.npz").exists())
    r_gt_vals = [float(json.loads((s / "meta.json").read_text(encoding="utf-8"))["R_GT_emmert"]) for s in scenes]
    corridors_out: list[dict[str, Any]] = []
    for mkey in model_keys:
        spec = MODEL_SPECS[mkey]
        npz_p = preds_dir / mkey / "corridors.npz"
        if not npz_p.exists():
            continue
        zp = np.load(npz_p)
        r_no_list, r_sh_list = [], []
        for sdir in scenes:
            k_no, k_sh = f"{sdir.name}__noshadow", f"{sdir.name}__shadow"
            if k_no not in zp.files or k_sh not in zp.files:
                continue
            gt = np.load(sdir / "gt_and_masks.npz")
            gt_z = gt["gt_z_empty"] if "gt_z_empty" in gt.files else gt["gt_z"]
            pair = measure_corridor_pair(
                zp[k_no], zp[k_sh], gt["mask_near"] > 0, gt["mask_far"] > 0, spec.raw_output_type, gt_z_empty=gt_z
            )
            r_no_list.append(pair["R_noshadow"])
            r_sh_list.append(pair["R_shadow"])
        mode = "raw_metric" if spec.raw_output_type == "metric_depth" else "bg_aligned_relative"
        corridors_out.append({
            "model": mkey,
            "label": spec.label,
            "mode": mode,
            "float_R": round(float(np.nanmean(r_no_list)), 4) if r_no_list else None,
            "shadow_R": round(float(np.nanmean(r_sh_list)), 4) if r_sh_list else None,
        })
    return corridors_out, (round(float(np.mean(r_gt_vals)), 3) if r_gt_vals else 1.901)


def main() -> None:
    """CLI entry point for Experiment 5 calibrated corridor analysis."""
    parser = argparse.ArgumentParser(description="Analyze Experiment 5 corridor predictions into canonical JSON.")
    parser.add_argument("--stim-dir", required=True, help="Experiment 5 stimulus directory.")
    parser.add_argument("--preds-dir", required=True, help="Predictions directory produced by scripts/infer.py.")
    parser.add_argument("--out", required=True, help="Output JSON path (same schema as results/exp5_corridors_and_ladder.json).")
    parser.add_argument("--models", default="all", help="'all' or comma-separated model keys.")
    args = parser.parse_args()

    stim_dir = Path(args.stim_dir)
    preds_dir = Path(args.preds_dir)
    keys = (
        [k for k, s in MODEL_SPECS.items() if "exp5" in s.experiments]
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
            tag = "shadow" if meta.get("contact_shadow", True) else "noshadow"
            by_corr.setdefault(cidx, {})[tag] = (stem, meta)
            if "r_gt" in meta:
                r_gt_vals.append(float(meta["r_gt"]))

        corridors_out = []
        for mkey in keys:
            spec = MODEL_SPECS[mkey]
            npz_p = preds_dir / mkey / "corridors.npz"
            if not npz_p.exists():
                continue
            zp = np.load(npz_p)
            r_no_list, r_sh_list = [], []
            for cidx in sorted(by_corr):
                entry = by_corr[cidx]
                if "noshadow" in entry and "shadow" in entry:
                    s_no, _ = entry["noshadow"]
                    s_sh, _ = entry["shadow"]
                    if s_no in zp.files and s_sh in zp.files:
                        gt = np.load(stim_dir / f"{s_sh}_gt_depth.npy")
                        masks = np.load(stim_dir / f"{s_sh}_masks.npz")
                        pair = measure_corridor_pair(
                            zp[s_no], zp[s_sh], masks["near"], masks["far"], spec.raw_output_type, gt_z_empty=gt
                        )
                        r_no_list.append(pair["R_noshadow"])
                        r_sh_list.append(pair["R_shadow"])
                elif "shadow" in entry:
                    s_sh, _ = entry["shadow"]
                    if s_sh in zp.files:
                        gt = np.load(stim_dir / f"{s_sh}_gt_depth.npy")
                        masks = np.load(stim_dir / f"{s_sh}_masks.npz")
                        pair = measure_corridor_pair(
                            zp[s_sh], zp[s_sh], masks["near"], masks["far"], spec.raw_output_type, gt_z_empty=gt
                        )
                        r_sh_list.append(pair["R_shadow"])
            mode = "raw_metric" if spec.raw_output_type == "metric_depth" else "bg_aligned_relative"
            corridors_out.append({
                "model": mkey,
                "label": spec.label,
                "mode": mode,
                "float_R": round(float(np.nanmean(r_no_list)), 4) if r_no_list else None,
                "shadow_R": round(float(np.nanmean(r_sh_list)), 4) if r_sh_list else None,
            })
        r_gt = round(float(np.mean(r_gt_vals)), 3) if r_gt_vals else 1.901
        n_corr = len(by_corr)

    out_obj = {
        "experiment": "exp5_corridors_and_ladder",
        "R_GT_corridors": r_gt,
        "R_GT_ladder": 1.902,
        "corridors": corridors_out,
        "ladder_pct": {},
        "human_study": {
            "survey": "Survey v4",
            "url": "https://incandescent-hotteok-387c0c.netlify.app",
            "status": "Data collection under way (target N >= 20)",
        },
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out_obj, indent=2), encoding="utf-8")
    print(f"[EXP 5] Analyzed {len(corridors_out)} model(s) across {n_corr} corridor(s) -> {out_path}")


if __name__ == "__main__":
    main()
