"""Generate Paper Figure 2: Experiment 5 shadow-vs.-size 2x2 factorial effects and world heterogeneity."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def make_figure5(results_dir: Path, out_path: Path) -> Path:
    """Render Figure 2 from ``results/exp5_shadow_vs_size_factorial.json``."""
    data = json.loads((results_dir / "exp5_shadow_vs_size_factorial.json").read_text(encoding="utf-8"))
    models = sorted(data["models"], key=lambda m: float(m["bA"]) if m.get("bA") is not None else -999.0)
    labels = [f"{m['label']}{' *' if m.get('holm_sig_bA') else ''}" for m in models]
    y = np.arange(len(models))

    def _vals_and_err(key: str, ci_key: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        v = np.array([float(m[key]) if m.get(key) is not None else 0.0 for m in models], dtype=np.float64)
        lo_r = np.array([float(m[ci_key][0]) if (m.get(ci_key) and m[ci_key][0] is not None) else v[i] for i, m in enumerate(models)], dtype=np.float64)
        hi_r = np.array([float(m[ci_key][1]) if (m.get(ci_key) and m[ci_key][1] is not None) else v[i] for i, m in enumerate(models)], dtype=np.float64)
        return v, np.maximum(0.0, v - lo_r), np.maximum(0.0, hi_r - v)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 6.0), sharey=True, dpi=160)
    ba, ba_lo, ba_hi = _vals_and_err("bA", "bA_ci")
    bb, bb_lo, bb_hi = _vals_and_err("bB", "bB_ci")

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
        vals = [m.get("by_world_bA", {}).get(wk, np.nan) for m in models]
        if any(v is not None and np.isfinite(v) for v in vals):
            ax2.scatter(vals, y, color=wc, label=wn, s=42, alpha=0.9, edgecolor="#111111", linewidth=0.4)
    ax2.axvline(0.0, color="#333333", linestyle="--", linewidth=0.9)
    ax2.set_xlabel("Shadow Effect bA by 3D World", fontsize=10)
    ax2.set_title("(b) Cross-World Shadow Weight Heterogeneity (* Holm p < 0.05)", fontsize=11, fontweight="bold")
    ax2.legend(loc="lower right", fontsize=8.5)
    ax2.grid(axis="x", alpha=0.25)

    fig.suptitle("Experiment 5 (H3): Clean 2x2 Factorial Shadow-vs.-Size Cue Combination (52 Layouts, 14 Models)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.94))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=160)
    plt.close(fig)
    return out_path


def main() -> None:
    """CLI entry point for Figure 5."""
    parser = argparse.ArgumentParser(description="Generate Figure 5 (Experiment 5).")
    parser.add_argument("--results-dir", default="results")
    parser.add_argument("--out", default="figures_out/fig5_exp5_factorial.png")
    args = parser.parse_args()
    out = make_figure5(Path(args.results_dir), Path(args.out))
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
