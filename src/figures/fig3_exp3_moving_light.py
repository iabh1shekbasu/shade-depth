"""Generate Paper Figure 3: Experiment 3 false motion under pure moving cast shadows and orbiting sun."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def make_figure3(results_dir: Path, out_path: Path) -> Path:
    """Render Figure 3 from ``results/exp3_moving_light.json``."""
    data = json.loads((results_dir / "exp3_moving_light.json").read_text(encoding="utf-8"))
    models = sorted(data["models"], key=lambda m: m["pure_ref"])
    labels = [f"{m['label']} (G={m['G']:.2f})" for m in models]
    y = np.arange(len(models))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 6.0), sharey=True, dpi=160)
    pr = np.array([m["pure_ref"] for m in models])
    pr_lo = pr - np.array([m["pure_ref_ci"][0] for m in models])
    pr_hi = np.array([m["pure_ref_ci"][1] for m in models]) - pr
    pb = np.array([m["pure_bare"] for m in models])
    ax1.barh(y + 0.18, pr, height=0.34, color="#1f77b4", label="+3 Reference Poles (primary)")
    ax1.errorbar(pr, y + 0.18, xerr=[pr_lo, pr_hi], fmt="none", ecolor="#111111", capsize=2.5, elinewidth=1.0)
    ax1.barh(y - 0.18, pb, height=0.34, color="#aec7e8", label="Bare Floor")
    ax1.axvline(0.0, color="#333333", linestyle="--", linewidth=0.9)
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels, fontsize=8.8)
    ax1.set_xlabel("Normalized False Motion A / G (% of Real Motion) [95% CI]", fontsize=9.8)
    ax1.set_title("(a) Pure Moving Cast Shadows (Primary)", fontsize=11, fontweight="bold")
    ax1.legend(loc="lower right", fontsize=8.5)
    ax1.grid(axis="x", alpha=0.25)

    orb = np.array([m["orbit_ref"] for m in models])
    orb_lo = orb - np.array([m["orbit_ref_ci"][0] for m in models])
    orb_hi = np.array([m["orbit_ref_ci"][1] for m in models]) - orb
    ax2.barh(y, orb, color="#ff7f0e", alpha=0.85, edgecolor="#222222", linewidth=0.5)
    ax2.errorbar(orb, y, xerr=[orb_lo, orb_hi], fmt="none", ecolor="#111111", capsize=2.5, elinewidth=1.0)
    ax2.axvline(0.0, color="#333333", linestyle="--", linewidth=0.9)
    ax2.set_xlabel("Orbiting-Sun False Motion A_ref / G (%) [95% CI]", fontsize=9.8)
    ax2.set_title("(b) Orbiting Sun Side Check (Moving Ball Shading)", fontsize=11, fontweight="bold")
    ax2.grid(axis="x", alpha=0.25)

    fig.suptitle("Experiment 3: Moving Light, Stationary Ball Across All 14 Depth Models (24 Layouts)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.94))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=160)
    plt.close(fig)
    return out_path


def main() -> None:
    """CLI entry point for Figure 3."""
    parser = argparse.ArgumentParser(description="Generate Figure 3 (Experiment 3).")
    parser.add_argument("--results-dir", default="results")
    parser.add_argument("--out", default="figures_out/fig3_exp3_moving_light.png")
    args = parser.parse_args()
    out = make_figure3(Path(args.results_dir), Path(args.out))
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
