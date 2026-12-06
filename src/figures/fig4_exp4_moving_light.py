"""Generate Figure 4: Experiment 4 orbiting sun with 3 static poles vs bare floor (14 models)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def make_figure4(results_dir: Path, out_path: Path) -> Path:
    """Render Figure 4 from ``results/exp4_moving_light_final.json``."""
    data = json.loads((results_dir / "exp4_moving_light_final.json").read_text(encoding="utf-8"))
    models = sorted(data["models"], key=lambda m: float(m["orbit_poles_pct"]))
    labels = [f"{m['label']} ({'Video' if m['is_video'] else 'Frame'})" for m in models]
    y = np.arange(len(models))

    vp = np.array([float(m["orbit_poles_pct"]) for m in models], dtype=np.float64)
    p_lo = np.maximum(0.0, vp - np.array([float(m["orbit_poles_ci"][0]) for m in models]))
    p_hi = np.maximum(0.0, np.array([float(m["orbit_poles_ci"][1]) for m in models]) - vp)
    vb = np.array([float(m["orbit_bare_pct"]) for m in models], dtype=np.float64)
    b_lo = np.maximum(0.0, vb - np.array([float(m["orbit_bare_ci"][0]) for m in models]))
    b_hi = np.maximum(0.0, np.array([float(m["orbit_bare_ci"][1]) for m in models]) - vb)

    colors = ["#2ca02c" if m["is_video"] else "#1f77b4" for m in models]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.2, 6.0), sharey=True, dpi=160)

    ax1.barh(y, vp, color=colors, alpha=0.88, edgecolor="#222222", linewidth=0.6)
    ax1.errorbar(vp, y, xerr=[p_lo, p_hi], fmt="none", ecolor="#111111", elinewidth=1.1, capsize=2.8)
    ax1.axvline(0.0, color="#222222", linestyle="--", linewidth=1.0)
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels, fontsize=8.8)
    ax1.set_xlabel("Signed False Motion / Real-Motion Gain G (%) [95% CI]", fontsize=9.8)
    ax1.set_title("(a) Orbiting Sun With 3 Reference Poles (Green = Video)", fontsize=10.8, fontweight="bold")
    ax1.grid(axis="x", alpha=0.25)

    ax2.barh(y + 0.18, vb, height=0.34, color="#ff7f0e", alpha=0.85, edgecolor="#222222", linewidth=0.5, label="Bare floor (no poles)")
    ax2.errorbar(vb, y + 0.18, xerr=[b_lo, b_hi], fmt="none", ecolor="#333333", elinewidth=0.9, capsize=2.2)
    ax2.barh(y - 0.18, vp, height=0.34, color="#1f77b4", alpha=0.88, edgecolor="#222222", linewidth=0.5, label="With 3 static poles")
    ax2.errorbar(vp, y - 0.18, xerr=[p_lo, p_hi], fmt="none", ecolor="#111111", elinewidth=0.9, capsize=2.2)
    ax2.axvline(0.0, color="#222222", linestyle="--", linewidth=1.0)
    ax2.set_xlabel("Signed False Motion / Real-Motion Gain G (%)", fontsize=9.8)
    ax2.set_title("(b) Effect of 3 Reference Poles vs. Bare Floor (signed drift)", fontsize=10.8, fontweight="bold")
    ax2.legend(loc="lower right", fontsize=8.5)
    ax2.grid(axis="x", alpha=0.25)

    fig.suptitle(f"Experiment 4 (H2) • Moving light, still ball • {data['n_layouts']} layouts, {len(models)} models", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.94))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=160)
    plt.close(fig)
    return out_path


def main() -> None:
    """CLI entry point for Figure 4."""
    parser = argparse.ArgumentParser(description="Generate Figure 4 (Experiment 4 moving light).")
    parser.add_argument("--results-dir", default="results")
    parser.add_argument("--out", default="figures_out/fig4_exp4_moving_light.png")
    args = parser.parse_args()
    out = make_figure4(Path(args.results_dir), Path(args.out))
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
