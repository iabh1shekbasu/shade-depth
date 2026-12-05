#!/usr/bin/env python3
"""Score paired SHADE corridor images, including three independent Marigold seeds."""
import argparse
import json
import sys
from contextlib import ExitStack
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.measure.exp2_metrics import brunswik_ratio, measure_corridor_pair, thouless_ratio
from src.models.registry import MODEL_SPECS


def scenes(root):
    """Read released corridor folders or the flat Blender smoke-test format."""
    if (root / "corridors_stim").is_dir():
        root = root / "corridors_stim"
    folders = sorted(root.glob("*/gt_and_masks.npz"))
    for path in folders:
        name = path.parent.name
        with np.load(path) as data:
            yield (name, name + "__noshadow", name + "__shadow",
                   data["mask_near"], data["mask_far"], data["gt_z_empty"])
    if folders:
        return
    for path in sorted(root.glob("*_shadow_on_meta.json")):
        name = path.name.removesuffix("_shadow_on_meta.json")
        with np.load(root / f"{name}_shadow_on_masks.npz") as data:
            yield (name, name + "_shadow_off", name + "_shadow_on",
                   data["near"], data["far"], np.load(root / f"{name}_shadow_on_gt_depth.npy"))


def analyze(stim_dir, preds_dir, keys, seeds=(0, 1, 2), r_gt=1.901):
    inputs = list(scenes(stim_dir))
    if not inputs or not keys or not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("Expected corridor scenes, model keys and unique seeds")
    results = []
    for key in keys:
        spec = MODEL_SPECS[key]
        tags = [f"{key}_s{i}" for i in seeds] if key == "marigold" else [key]
        rows = []
        with ExitStack() as stack:
            predictions = [stack.enter_context(np.load(preds_dir / tag / "corridors.npz")) for tag in tags]
            for name, off, on, near, far, gt in inputs:
                pairs = [measure_corridor_pair(p[off], p[on], near, far, spec.raw_output_type,
                                               gt_z_empty=gt, r_gt=r_gt) for p in predictions]
                row = {"corridor": name}
                for state in ("shadow_off", "shadow_on"):
                    ratios = [pair["R_" + state] for pair in pairs]
                    if not all(np.isfinite(x) and x > 0 for x in ratios):
                        raise ValueError(f"Invalid depth ratio for {key}/{name}/{state}")
                    row["R_" + state] = float(np.mean(ratios))
                rows.append(row)
        mode = "raw_metric" if spec.raw_output_type == "metric_depth" else "bg_aligned_relative"
        if key == "metric3d_vitl":
            mode = "raw_metric_exact_fx"
        record = dict(model=key, label=spec.label, mode=mode, per_corridor=rows)
        for state in ("shadow_off", "shadow_on"):
            ratios = np.array([row["R_" + state] for row in rows])
            ratio = float(ratios.mean())
            record[state + "_R"] = round(ratio, 4)
            record["pct_of_truth_" + state] = round(100 * brunswik_ratio(ratio, r_gt), 2)
            record["thouless_" + state] = round(thouless_ratio(ratio, r_gt), 4)
            record["mae_ratio_" + state.split("_")[1]] = round(float(np.abs(ratios - r_gt).mean()), 5)
        results.append(record)
    return dict(experiment="exp2_corridors", hypothesis="H1", n_corridors=len(inputs),
                n_models=len(results), conditions=["shadow_off", "shadow_on"], R_GT=r_gt, corridors=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("stim-dir", "preds-dir", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--models", default="all")
    parser.add_argument("--seeds", default="0,1,2")
    args = parser.parse_args()
    keys = ([k for k, spec in MODEL_SPECS.items() if "exp2" in spec.experiments]
            if args.models == "all" else [s.strip() for s in args.models.split(",")])
    result = analyze(args.stim_dir, args.preds_dir, keys, tuple(map(int, args.seeds.split(","))))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, allow_nan=False))
    print(f"Scored {len(keys)} models across {result['n_corridors']} corridors.")


if __name__ == "__main__":
    main()
