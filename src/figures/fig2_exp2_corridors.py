"""Generate Figure 2: Experiment 2 corridors (shadow off vs shadow on, Brunswik and Thouless ratios)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def make_figure2(results_dir: Path, out_path: Path) -> Path:
    """Render Figure 2 from ``results/exp2_corridors_final.json``."""
    data = json.loads((results_dir / "exp2_corridors_final.json").read_text(encoding="utf-8"))
    models = data["corridors"]
    r_gt = float(data["R_GT"])
    labels = [m["label"] for m in models]
    x = np.arange(len(models))
    w = 0.36

    r_off = np.array([float(m["shadow_off_R"]) for m in models], dtype=np.float64)
    r_on = np.array([float(m["shadow_on_R"]) for m in models], dtype=np.float64)
    br_off = np.array([float(m["pct_of_truth_shadow_off"]) for m in models], dtype=np.float64)
    br_on = np.array([float(m["pct_of_truth_shadow_on"]) for m in models], dtype=np.float64)
    th_off = np.array([float(m["thouless_shadow_off"]) for m in models], dtype=np.float64)
    th_on = np.array([float(m["thouless_shadow_on"]) for m in models], dtype=np.float64)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(18, 6.2), dpi=160)

    ax1.bar(x - w / 2, r_off, width=w, color="#8faadc", edgecolor="#222222", linewidth=0.6, label="Shadow off (N2-style control)")
    ax1.bar(x + w / 2, r_on, width=w, color="#1f77b4", edgecolor="#222222", linewidth=0.6, label="Shadow on")
    ax1.axhline(r_gt, color="#d62728", linestyle="--", linewidth=1.2, label=f"Ground truth R_GT = {r_gt:.3f}")
    ax1.axhline(1.0, color="#666666", linestyle=":", linewidth=1.0, label="No size constancy (R = 1.0)")
    for i in range(len(models)):
        ax1.text(x[i] - w / 2, r_off[i] + 0.03, f"{r_off[i]:.2f}", ha="center", va="bottom", fontsize=8.5)
        ax1.text(x[i] + w / 2, r_on[i] + 0.03, f"{r_on[i]:.2f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, rotation=38, ha="right", fontsize=9.5)
    ax1.set_ylabel("Predicted Depth Ratio R = Z_far / Z_near", fontsize=10)
    ax1.set_ylim(0.85, 2.25)
    ax1.set_title("(a) Depth Ratio R Across 4 Rendered Corridors", fontsize=11, fontweight="bold")
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.29), ncol=2, fontsize=8.5)
    ax1.grid(axis="y", alpha=0.25)

    ax2.bar(x - w / 2, br_off, width=w, color="#b8cfe5", edgecolor="#222222", linewidth=0.6, label="Brunswik % of truth (shadow off)")
    ax2.bar(x + w / 2, br_on, width=w, color="#2b6cb0", edgecolor="#222222", linewidth=0.6, label="Brunswik % of truth (shadow on)")
    ax2.scatter(x - w / 2, th_off * 100.0, color="#e67e22", marker="D", s=46, zorder=5, edgecolor="#222222", linewidth=0.5, label="Thouless x 100 (shadow off)")
    ax2.scatter(x + w / 2, th_on * 100.0, color="#c0392b", marker="o", s=52, zorder=5, edgecolor="#222222", linewidth=0.5, label="Thouless x 100 (shadow on)")
    ax2.axhline(100.0, color="#d62728", linestyle="--", linewidth=1.1)
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, rotation=38, ha="right", fontsize=9.5)
    ax2.set_ylabel("Constancy Ratio (% of Truth / Thouless x 100)", fontsize=10)
    ax2.set_ylim(0.0, 128.0)
    ax2.set_title("(b) Brunswik (% of Truth) and Thouless Ratios", fontsize=11, fontweight="bold")
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.29), ncol=2, fontsize=8.0)
    ax2.grid(axis="y", alpha=0.25)

    fig.suptitle(f"Experiment 2 (H1) • Contact shadows in {data['n_corridors']} corridors • {len(models)} models", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.94))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=160)
    plt.close(fig)
    return out_path


def main() -> None:
    """CLI entry point for Figure 2."""
    parser = argparse.ArgumentParser(description="Generate Figure 2 (Experiment 2 corridors).")
    parser.add_argument("--results-dir", default="results")
    parser.add_argument("--out", default="figures_out/fig2_exp2_corridors.png")
    args = parser.parse_args()
    out = make_figure2(Path(args.results_dir), Path(args.out))
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
