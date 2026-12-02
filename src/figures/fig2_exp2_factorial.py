"""Generate Paper Figure 2: Experiment 2 shadow-vs.-size 2x2 factorial effects and world heterogeneity."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def make_figure2(results_dir: Path, out_path: Path) -> Path:
    """Render Figure 2 from ``results/exp2_shadow_vs_size_factorial.json``."""
    data = json.loads((results_dir / "exp2_shadow_vs_size_factorial.json").read_text(encoding="utf-8"))
    models = sorted(data["models"], key=lambda m: m["bA"])
    labels = [f"{m['label']}{' *' if m['holm_sig_bA'] else ''}" for m in models]
    y = np.arange(len(models))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 6.0), sharey=True, dpi=160)
    ba = np.array([m["bA"] for m in models])
    ba_lo = ba - np.array([m["bA_ci"][0] for m in models])
    ba_hi = np.array([m["bA_ci"][1] for m in models]) - ba
    bb = np.array([m["bB"] for m in models])
    bb_lo = bb - np.array([m["bB_ci"][0] for m in models])
    bb_hi = np.array([m["bB_ci"][1] for m in models]) - bb

    ax1.barh(y + 0.18, ba, height=0.34, color="#1f77b4", label="Shadow effect bA")
    ax1.errorbar(ba, y + 0.18, xerr=[ba_lo, ba_hi], fmt="none", ecolor="#111111", capsize=2.5, elinewidth=1.0)
    ax1.barh(y - 0.18, bb, height=0.34, color="#ff7f0e", label="Opposing size bB")
    ax1.errorbar(bb, y - 0.18, xerr=[bb_lo, bb_hi], fmt="none", ecolor="#111111", capsize=2.5, elinewidth=1.0)
    ax1.axvline(0.0, color="#333333", linestyle="--", linewidth=0.9)
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels, fontsize=9.0)
    ax1.set_xlabel("Core 2x2 Contrast [95% CI]", fontsize=10)
    ax1.set_title("(a) Shadow Pull (bA) vs. Opposing Size (bB)", fontsize=11, fontweight="bold")
    ax1.legend(loc="lower right", fontsize=8.5)
    ax1.grid(axis="x", alpha=0.25)

    world_keys = ["E1", "E2", "E3", "E4"]
    world_names = ["E1 Room", "E2 Lawn", "E3 Wood", "E4 Granite"]
    world_colors = ["#2ca02c", "#1f77b4", "#d62728", "#9467bd"]
    for wk, wn, wc in zip(world_keys, world_names, world_colors):
        vals = [m["by_world_bA"][wk] for m in models]
        ax2.scatter(vals, y, color=wc, label=wn, s=42, alpha=0.9, edgecolor="#111111", linewidth=0.4)
    ax2.axvline(0.0, color="#333333", linestyle="--", linewidth=0.9)
    ax2.set_xlabel("Shadow Effect bA by 3D World", fontsize=10)
    ax2.set_title("(b) Cross-World Shadow Weight Heterogeneity (* Holm p < 0.05)", fontsize=11, fontweight="bold")
    ax2.legend(loc="lower right", fontsize=8.5)
    ax2.grid(axis="x", alpha=0.25)

    fig.suptitle("Experiment 2 (H3): Clean 2x2 Factorial Shadow-vs.-Size Cue Combination (52 Layouts, 14 Models)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.94))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=160)
    plt.close(fig)
    return out_path


def main() -> None:
    """CLI entry point for Figure 2."""
    parser = argparse.ArgumentParser(description="Generate Figure 2 (Experiment 2).")
    parser.add_argument("--results-dir", default="results")
    parser.add_argument("--out", default="figures_out/fig2_exp2_factorial.png")
    args = parser.parse_args()
    out = make_figure2(Path(args.results_dir), Path(args.out))
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
