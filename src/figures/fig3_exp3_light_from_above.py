"""Generate Figure 3: Experiment 3 light-from-above footprints (24-dir bump share, upright angled flips, SUN397 FT)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def make_figure3(results_dir: Path, out_path: Path) -> Path:
    """Render Figure 3 from ``results/exp3_light_from_above_final.json``."""
    data = json.loads((results_dir / "exp3_light_from_above_final.json").read_text(encoding="utf-8"))
    if "sun397_rotation_finetune" not in data:
        # Fresh relief-only runs have no held-out photo predictions.
        rows = data["footprint_models"]
        if not rows:
            raise ValueError("No relief predictions to plot")
        fig, ax = plt.subplots(figsize=(10, max(3, len(rows) * 0.48 + 2)))
        y = np.arange(len(rows))
        for delta, key, label in [(-0.22, "camA_flip180", "Overhead rotation"),
                                  (0, "camB_crop_front_vs_back_flip", "Angled crop, relit"),
                                  (0.22, "camB_full_front_vs_back_flip", "Angled full, relit")]:
            vals = [float(r[key]) * 100 if r.get(key) is not None else np.nan for r in rows]
            ax.barh(y + delta, vals, height=.21, label=label)
        ax.set_yticks(y, [r["label"] for r in rows])
        ax.set_xlabel("Judgments that reversed (%)")
        ax.legend(loc="lower center", bbox_to_anchor=(.5, 1), ncol=3)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        fig.tight_layout()
        fig.savefig(out_path)
        plt.close(fig)
        return out_path
    azs = np.array(data["azimuths_deg"], dtype=np.float64)
    fp = data["footprint_models"]
    by_m = {m["model"]: m for m in fp}
    sun = data["sun397_rotation_finetune"]["models"]
    split = data["local_tilt_vs_horizon_split"]

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(16.5, 5.8), dpi=160, gridspec_kw={"width_ratios": [1.15, 1.55, 0.9]})

    # (a) 24-direction bump share by bright-side direction for representative sphere-passing models
    picks = [
        ("da2_large", "DA-V2-Large", "#d62728"),
        ("da3mono_large", "DA3-Mono-Large", "#1f77b4"),
        ("moge2_normal", "MoGe-2 Normals", "#2ca02c"),
        ("da2_large_rotft", "DA-V2-L (RotFT)", "#9467bd"),
    ]
    for mk, lbl, col in picks:
        if mk in by_m:
            bs = np.array(by_m[mk]["bump_share_24"], dtype=np.float64) * 100.0
            phi0 = by_m[mk]["phi0_deg"]
            ax1.plot(azs, bs, marker="o", markersize=3.5, linewidth=1.8, color=col, label=f"{lbl} (phi0={phi0:+.1f} deg)")
    ax1.axhline(50.0, color="#666666", linestyle=":", linewidth=0.9)
    ax1.axvline(0.0, color="#999999", linestyle="--", linewidth=0.8)
    ax1.axvline(180.0, color="#999999", linestyle="--", linewidth=0.8)
    ax1.set_xticks([0, 90, 180, 270, 345])
    ax1.set_xticklabels(["0\n(Top)", "90\n(Right)", "180\n(Bot)", "270\n(Left)", "345"])
    ax1.set_ylim(-4, 105)
    ax1.set_xlabel("Bright-Side Direction in Image (deg)", fontsize=9.5)
    ax1.set_ylabel("Bump-Answer Share (%)", fontsize=9.5)
    ax1.set_title("(a) Overhead 24-Direction Bump Share", fontsize=10.5, fontweight="bold")
    ax1.legend(loc="lower left", fontsize=7.8)
    ax1.grid(alpha=0.25)

    # (b) Overhead 180-deg flip vs upright angled cropped & full front-vs-back flip
    ordered = sorted(fp, key=lambda r: float(r["camA_flip180"]))
    y = np.arange(len(ordered))
    lbls = [f"{r['label']}{'' if r['pass_sphere_090'] else ' (sph fail)'}" for r in ordered]
    cA = np.array([float(r["camA_flip180"]) * 100.0 for r in ordered])
    crB = np.array([float(r["camB_crop_front_vs_back_flip"]) * 100.0 for r in ordered])
    fuB = np.array([float(r["camB_full_front_vs_back_flip"]) * 100.0 for r in ordered])
    alphas = [0.92 if r["pass_sphere_090"] else 0.35 for r in ordered]

    for i in range(len(ordered)):
        ax2.barh(y[i] + 0.25, cA[i], height=0.24, color="#d62728", alpha=alphas[i], label="Overhead Cam A (180 deg turn)" if i == 0 else None)
        ax2.barh(y[i], crB[i], height=0.24, color="#ff7f0e", alpha=alphas[i], label="Angled Cropped (upright front vs back)" if i == 0 else None)
        ax2.barh(y[i] - 0.25, fuB[i], height=0.24, color="#1f77b4", alpha=alphas[i], label="Angled Full (upright front vs back)" if i == 0 else None)
    ax2.set_yticks(y)
    ax2.set_yticklabels(lbls, fontsize=8.0)
    ax2.set_xlabel("Polarity Flip Rate (%)", fontsize=9.5)
    ax2.set_xlim(0, 92)
    ax2.set_title(
        f"(b) Overhead vs. Upright Angled ({split['local_oblique_pct']:.1f}% Local Tilt / {split['horizon_pct']:.1f}% Horizon)",
        fontsize=10.0,
        fontweight="bold",
    )
    ax2.legend(loc="lower right", fontsize=7.6)
    ax2.grid(axis="x", alpha=0.25)

    # (c) Ordinary SUN397 rotation fine-tuning global 180-deg error
    sx = np.arange(len(sun))
    eb = [float(r["err180_base"]) for r in sun]
    ef = [float(r["err180_ft"]) for r in sun]
    ax3.bar(sx - 0.18, eb, width=0.34, color="#8c8c8c", edgecolor="#222222", linewidth=0.6, label="Base model")
    ax3.bar(sx + 0.18, ef, width=0.34, color="#2ca02c", edgecolor="#222222", linewidth=0.6, label="Rotation fine-tuned (10k steps)")
    for i in range(len(sun)):
        ax3.text(sx[i] + 0.18, ef[i] + 0.008, f"-{sun[i]['err180_reduction_pct']:.0f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#1e7e34")
    ax3.set_xticks(sx)
    ax3.set_xticklabels([r["label"].replace("DA-V2-", "DA2-") for r in sun], fontsize=9.0)
    ax3.set_ylabel("Upside-Down Global Depth Error (MAE)", fontsize=9.5)
    ax3.set_ylim(0, 0.35)
    ax3.set_title("(c) Ordinary SUN397 Rotation FT", fontsize=10.5, fontweight="bold")
    ax3.legend(loc="upper right", fontsize=7.8)
    ax3.grid(axis="y", alpha=0.25)

    fig.suptitle("Experiment 3 (H2): Light-From-Above Prior on 40 3D Footprints/Craters and Ordinary SUN397 Rotation Fine-Tuning", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.94))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=160)
    plt.close(fig)
    return out_path


def main() -> None:
    """CLI entry point for Figure 3."""
    parser = argparse.ArgumentParser(description="Generate Figure 3 (Experiment 3 light from above).")
    parser.add_argument("--results-dir", default="results")
    parser.add_argument("--out", default="figures_out/fig3_exp3_light_from_above.png")
    args = parser.parse_args()
    out = make_figure3(Path(args.results_dir), Path(args.out))
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
