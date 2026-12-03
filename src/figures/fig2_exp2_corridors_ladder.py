"""Generate Paper Figure 5: Experiment 2 corridor distance scaling and 6-stage realism ladder."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def make_figure2(results_dir: Path, out_path: Path) -> Path:
    """Render Figure 5 from ``results/exp2_corridors_and_ladder.json``."""
    data = json.loads((results_dir / "exp2_corridors_and_ladder.json").read_text(encoding="utf-8"))
    corr = data["corridors"]
    r_gt = float(data["R_GT_corridors"])
    ladder = data["ladder_pct"]
    stages = ["blank", "scrambled", "ponzo", "wire", "clay", "pbr"]
    stage_labels = ["Blank", "Scrambled", "Ponzo", "Wireframe", "Clay", "PBR Hall"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 5.4), dpi=160)
    x = np.arange(len(corr))
    flt = [m["float_R"] for m in corr]
    shd = [m["shadow_R"] for m in corr]
    ax1.bar(x - 0.18, flt, width=0.34, color="#aec7e8", label="Floating spheres")
    ax1.bar(x + 0.18, shd, width=0.34, color="#1f77b4", label="+ Contact shadows")
    ax1.axhline(r_gt, color="#d62728", linestyle="--", linewidth=1.2, label=f"Physical GT (R={r_gt:.3f})")
    ax1.axhline(1.0, color="#555555", linestyle=":", linewidth=0.9, label="Equal depth (R=1.0)")
    ax1.set_xticks(x)
    ax1.set_xticklabels([m["label"] for m in corr], rotation=20, ha="right", fontsize=9.0)
    ax1.set_ylabel("Predicted Distance Ratio R = Z_far / Z_near", fontsize=10)
    ax1.set_title("(a) 4 Calibrated 3D Cycles Corridors (6 Models)", fontsize=11, fontweight="bold")
    ax1.legend(loc="lower right", fontsize=8.0)
    ax1.grid(axis="y", alpha=0.25)

    sx = np.arange(len(stages))
    model_styles = [
        ("depthpro", "Depth Pro", "#1f77b4", "o"),
        ("moge2", "MoGe-2", "#2ca02c", "s"),
        ("metric3d_vitl", "Metric3D v2", "#9467bd", "^"),
        ("zoedepth", "ZoeDepth", "#ff7f0e", "D"),
    ]
    for key, label, col, mk in model_styles:
        if key not in ladder:
            continue
        vals = [ladder[key].get(f"{st}|sphere_shadow", np.nan) for st in stages]
        ax2.plot(sx, vals, color=col, marker=mk, linewidth=1.8, markersize=6, label=f"{label} (+shadow)")
    ax2.axhline(90.2, color="#d62728", linestyle="--", linewidth=1.2, label="Physical GT (+90.2%)")
    ax2.axhline(0.0, color="#555555", linestyle=":", linewidth=0.9)
    ax2.set_xticks(sx)
    ax2.set_xticklabels(stage_labels, fontsize=9.2)
    ax2.set_ylabel("Predicted Depth Expansion (%)", fontsize=10)
    ax2.set_title("(b) 6-Stage Realism Ladder (+Contact Shadow)", fontsize=11, fontweight="bold")
    ax2.legend(loc="upper left", fontsize=8.0)
    ax2.grid(axis="y", alpha=0.25)

    fig.suptitle("Experiment 2: Calibrated Corridor Distance Scaling and 6-Stage Control Ladder", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.94))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=160)
    plt.close(fig)
    return out_path


def main() -> None:
    """CLI entry point for Figure 2."""
    parser = argparse.ArgumentParser(description="Generate Figure 2 (Experiment 2).")
    parser.add_argument("--results-dir", default="results")
    parser.add_argument("--out", default="figures_out/fig2_exp2_corridors_ladder.png")
    args = parser.parse_args()
    out = make_figure2(Path(args.results_dir), Path(args.out))
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
