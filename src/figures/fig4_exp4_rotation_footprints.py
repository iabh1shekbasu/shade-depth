"""Generate Paper Figure 4: Experiment 4 SUN397 rotation fine-tuning and 3D footprint flip rescue."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def make_figure4(results_dir: Path, out_path: Path) -> Path:
    """Render Figure 4 from ``results/exp4_rotation_and_footprints.json``."""
    data = json.loads((results_dir / "exp4_rotation_and_footprints.json").read_text(encoding="utf-8"))
    sun = [m for m in data.get("sun397_models", []) if m.get("model") in ("da2_small", "da2_base", "da2_large")]
    fp_raw = [m for m in data.get("footprint_models", []) if m.get("pass_sphere_090") is not False]
    fp = sorted(fp_raw, key=lambda m: float(m["camA_flip180"]) if m.get("camA_flip180") is not None else 0.0)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 5.8), dpi=160)
    if sun:
        x = np.arange(len(sun))
        base_err = [m["err180_base"] for m in sun]
        ft_err = [m["err180_ft"] for m in sun]
        shifts = [abs(m["pooled_shift180"]) for m in sun]
        ax1.bar(x - 0.18, base_err, width=0.34, color="#aec7e8", label="Zero-shot 180 deg error")
        ax1.bar(x + 0.18, ft_err, width=0.34, color="#1f77b4", label="10k-step RotFT 180 deg error")
        for idx, sh in enumerate(shifts):
            ax1.text(idx, max(base_err[idx], ft_err[idx]) + 0.012, f"|shift|={sh:.1f} deg", ha="center", fontsize=8.5)
        ax1.set_xticks(x)
        ax1.set_xticklabels([f"{m['label']}\n({m['params']})" for m in sun], fontsize=9.5)
        ax1.legend(loc="upper right", fontsize=8.5)
    ax1.set_ylabel("Global 180 deg Inconsistency Error", fontsize=10)
    ax1.set_ylim(0.0, 0.36)
    ax1.set_title("(a) Equal-Step 10k Rotation Fine-Tuning (SUN397)", fontsize=11, fontweight="bold")
    ax1.grid(axis="y", alpha=0.25)

    y = np.arange(len(fp))
    cam_a = [100.0 * m["camA_flip180"] if m.get("camA_flip180") is not None else np.nan for m in fp]
    crop_b = [100.0 * m["camB_crop_flip180"] if m.get("camB_crop_flip180") is not None else np.nan for m in fp]
    full_b = [100.0 * m["camB_full_flip180"] if m.get("camB_full_flip180") is not None else np.nan for m in fp]
    ax2.scatter(cam_a, y, color="#d62728", s=46, label="Cam A (nadir)", zorder=3)
    ax2.scatter(crop_b, y, color="#ff7f0e", s=46, marker="s", label="Cropped Cam B (no horizon)", zorder=3)
    ax2.scatter(full_b, y, color="#2ca02c", s=46, marker="^", label="Full Cam B (oblique)", zorder=3)
    for idx in range(len(fp)):
        if np.isfinite(full_b[idx]) and np.isfinite(cam_a[idx]):
            ax2.plot([full_b[idx], cam_a[idx]], [idx, idx], color="#999999", linewidth=1.0, zorder=1)
    ax2.set_yticks(y)
    ax2.set_yticklabels([m["label"] for m in fp], fontsize=8.5)
    ax2.set_xlabel("180 deg Illumination Flip Rate (%)", fontsize=10)
    ax2.set_title("(b) 3D Footprints & Craters: Oblique Geometry Rescue", fontsize=11, fontweight="bold")
    ax2.legend(loc="lower right", fontsize=8.0)
    ax2.grid(axis="x", alpha=0.25)

    fig.suptitle("Experiment 4 (H2): Screen-Locked Light-from-Above Prior and Oblique Geometry Rescue", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.94))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=160)
    plt.close(fig)
    return out_path


def main() -> None:
    """CLI entry point for Figure 4."""
    parser = argparse.ArgumentParser(description="Generate Figure 4 (Experiment 4).")
    parser.add_argument("--results-dir", default="results")
    parser.add_argument("--out", default="figures_out/fig4_exp4_rotation_footprints.png")
    args = parser.parse_args()
    out = make_figure4(Path(args.results_dir), Path(args.out))
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
