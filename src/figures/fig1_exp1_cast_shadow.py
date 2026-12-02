"""Generate Paper Figure 1: Experiment 1 cast-shadow pull (S1 - N2) and N2 lighting decomposition."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

_FAMILY_COLORS = {"metric": "#1f77b4", "relative": "#d62728", "diffusion": "#9467bd"}


def make_figure1(results_dir: Path, out_path: Path) -> Path:
    """Render Figure 1 from ``results/exp1_cast_shadow_lighting.json``."""
    data = json.loads((results_dir / "exp1_cast_shadow_lighting.json").read_text(encoding="utf-8"))
    models = sorted(
        data["models"],
        key=lambda m: float(m["s1_vs_n2"]) if m.get("s1_vs_n2") is not None else -999.0,
    )
    labels = [m["label"] for m in models]
    y = np.arange(len(models))
    colors = [_FAMILY_COLORS.get(m["family"], "#555555") for m in models]

    def _vals_and_err(key: str, ci_key: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        v = np.array([float(m[key]) if m.get(key) is not None else 0.0 for m in models], dtype=np.float64)
        lo_raw = np.array([float(m[ci_key][0]) if (m.get(ci_key) and m[ci_key][0] is not None) else v[i] for i, m in enumerate(models)], dtype=np.float64)
        hi_raw = np.array([float(m[ci_key][1]) if (m.get(ci_key) and m[ci_key][1] is not None) else v[i] for i, m in enumerate(models)], dtype=np.float64)
        return v, np.maximum(0.0, v - lo_raw), np.maximum(0.0, hi_raw - v)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.4), sharey=True, dpi=160)
    vals, lo, hi = _vals_and_err("s1_vs_n2", "s1_vs_n2_ci")
    ax1.barh(y, vals, color=colors, alpha=0.88, edgecolor="#222222", linewidth=0.6)
    ax1.errorbar(vals, y, xerr=[lo, hi], fmt="none", ecolor="#111111", elinewidth=1.2, capsize=3)
    ax1.axvline(0.0, color="#333333", linestyle="--", linewidth=0.9)
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels, fontsize=9.5)
    ax1.set_xlabel("Pure Cast-Shadow Pull w_s(S1 - N2) [95% CI]", fontsize=10)
    ax1.set_title("(a) Pure Cast-Shadow Depth Pull", fontsize=11, fontweight="bold")
    ax1.grid(axis="x", alpha=0.25)

    n2_vals, n2_lo, n2_hi = _vals_and_err("n2_slope_1d", "n2_slope_1d_ci")
    ax2.barh(y, n2_vals, color=colors, alpha=0.88, edgecolor="#222222", linewidth=0.6)
    ax2.errorbar(n2_vals, y, xerr=[n2_lo, n2_hi], fmt="none", ecolor="#111111", elinewidth=1.2, capsize=3)
    ax2.axvline(0.0, color="#333333", linestyle="--", linewidth=0.9)
    ax2.set_xlabel("No-Shadow Room-Lighting Slope (N2) [95% CI]", fontsize=10)
    ax2.set_title("(b) Room-Lighting Drift Without Cast Shadow (N2)", fontsize=11, fontweight="bold")
    ax2.grid(axis="x", alpha=0.25)

    fig.suptitle("Experiment 1 (H1): Cast-Shadow Pull vs. Non-Shadow Lighting Slope (12 Rooms, 11 Models)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.94))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=160)
    plt.close(fig)
    return out_path


def main() -> None:
    """CLI entry point for Figure 1."""
    parser = argparse.ArgumentParser(description="Generate Figure 1 (Experiment 1).")
    parser.add_argument("--results-dir", default="results")
    parser.add_argument("--out", default="figures_out/fig1_exp1_cast_shadow.png")
    args = parser.parse_args()
    out = make_figure1(Path(args.results_dir), Path(args.out))
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
