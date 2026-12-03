"""Generate Paper Figure 3: Experiment 4 false motion under pure moving cast shadows and orbiting sun."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def make_figure4(results_dir: Path, out_path: Path) -> Path:
    """Render Figure 3 from ``results/exp4_moving_light.json``."""
    data = json.loads((results_dir / "exp4_moving_light.json").read_text(encoding="utf-8"))
    models = sorted(data["models"], key=lambda m: float(m["pure_ref"]) if m.get("pure_ref") is not None else 999.0)
    labels = [
        f"{m['label']} (G={m['G']:.2f})" if m.get("G") is not None else m["label"]
        for m in models
    ]
    y = np.arange(len(models))

    def _vals_and_err(key: str, ci_key: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        v = np.array([float(m[key]) if m.get(key) is not None else 0.0 for m in models], dtype=np.float64)
        lo_r = np.array([float(m[ci_key][0]) if (m.get(ci_key) and m[ci_key][0] is not None) else v[i] for i, m in enumerate(models)], dtype=np.float64)
        hi_r = np.array([float(m[ci_key][1]) if (m.get(ci_key) and m[ci_key][1] is not None) else v[i] for i, m in enumerate(models)], dtype=np.float64)
        return v, np.maximum(0.0, v - lo_r), np.maximum(0.0, hi_r - v)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 6.0), sharey=True, dpi=160)
    pr, pr_lo, pr_hi = _vals_and_err("pure_ref", "pure_ref_ci")
    pb = np.array([float(m["pure_bare"]) if m.get("pure_bare") is not None else 0.0 for m in models], dtype=np.float64)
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

    orb, orb_lo, orb_hi = _vals_and_err("orbit_ref", "orbit_ref_ci")
    ax2.barh(y, orb, color="#ff7f0e", alpha=0.85, edgecolor="#222222", linewidth=0.5)
    ax2.errorbar(orb, y, xerr=[orb_lo, orb_hi], fmt="none", ecolor="#111111", capsize=2.5, elinewidth=1.0)
    ax2.axvline(0.0, color="#333333", linestyle="--", linewidth=0.9)
    ax2.set_xlabel("Orbiting-Sun False Motion A_ref / G (%) [95% CI]", fontsize=9.8)
    ax2.set_title("(b) Orbiting Sun Side Check (Moving Ball Shading)", fontsize=11, fontweight="bold")
    ax2.grid(axis="x", alpha=0.25)

    fig.suptitle("Experiment 4: Moving Light, Stationary Ball Across All 14 Depth Models (24 Layouts)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.94))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=160)
    plt.close(fig)
    return out_path


def main() -> None:
    """CLI entry point for Figure 4."""
    parser = argparse.ArgumentParser(description="Generate Figure 4 (Experiment 4).")
    parser.add_argument("--results-dir", default="results")
    parser.add_argument("--out", default="figures_out/fig4_exp4_moving_light.png")
    args = parser.parse_args()
    out = make_figure4(Path(args.results_dir), Path(args.out))
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
