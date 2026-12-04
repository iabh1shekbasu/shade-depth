#!/usr/bin/env python3
"""Generate study-guide-style light and dark README figures from results/*_final.json only.

Outputs (saved to docs/readme/):
  - fig_exp1_{light,dark}.png         Exp 1: Cast shadow pull vs. shading-on-the-ball + multi-light
  - fig_exp2_{light,dark}.png         Exp 2: Corridors shadow off vs. shadow on (Brunswik & Thouless)
  - fig_exp3_{light,dark}.png         Exp 3: 24-dir bump share + overhead vs. angled flip rescue
  - fig_exp4_{light,dark}.png         Exp 4: Orbiting sun with 3 poles (signed) + bare floor ticks
  - fig_exp5_{light,dark}.png         Exp 5: Shadow vs. size cue weights + 4-world heatmap
  - fig_model_matrix_{light,dark}.png All 21 checkpoints at-a-glance color scorecard

Usage:
    python3 scripts/make_readme_figures.py
"""

from __future__ import annotations

import argparse
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
from typing import Any


def rhu(val: float, dec: int) -> str:
    q = Decimal("1") if dec == 0 else Decimal("1." + "0" * dec)
    return str(Decimal(str(val)).quantize(q, rounding=ROUND_HALF_UP))


def rhu_signed(val: float, dec: int) -> str:
    s = rhu(abs(val), dec)
    if val < 0 and float(s) != 0:
        return f"-{s}"
    if val > 0 and float(s) != 0:
        return f"+{s}"
    return f"-{s}" if val < 0 else f"+{s}"

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np


THEMES: dict[str, dict[str, str]] = {
    "light": {
        "bg": "#FFFFFF",
        "panel": "#F8FAFC",
        "text": "#1F2328",
        "muted": "#59636E",
        "grid": "#E5E7EB",
        "spine": "#D0D7DE",
        "coral": "#E05A47",
        "coral_soft": "#FDECE9",
        "coral_dark": "#B83B2A",
        "grey": "#8C959F",
        "grey_light": "#CBD5E1",
        "grey_soft": "#F1F5F9",
        "teal": "#0D9488",
        "teal_soft": "#E6F7F5",
        "blue": "#3B82F6",
        "blue_soft": "#EFF6FF",
        "amber": "#D97706",
        "amber_soft": "#FEF3C7",
        "zero": "#64748B",
    },
    "dark": {
        "bg": "#0D1117",
        "panel": "#161B22",
        "text": "#E6EDF3",
        "muted": "#8B949E",
        "grid": "#21262D",
        "spine": "#30363D",
        "coral": "#F27461",
        "coral_soft": "#3A1E1B",
        "coral_dark": "#FF9888",
        "grey": "#8B949E",
        "grey_light": "#484F58",
        "grey_soft": "#1C2128",
        "teal": "#2DD4BF",
        "teal_soft": "#12312E",
        "blue": "#60A5FA",
        "blue_soft": "#17253D",
        "amber": "#FBBF24",
        "amber_soft": "#342711",
        "zero": "#9CA3AF",
    },
}


def apply_style(th: dict[str, str]) -> None:
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
        "axes.facecolor": th["bg"],
        "figure.facecolor": th["bg"],
        "text.color": th["text"],
        "axes.labelcolor": th["text"],
        "xtick.color": th["muted"],
        "ytick.color": th["text"],
        "axes.edgecolor": th["spine"],
        "axes.linewidth": 0.8,
        "grid.color": th["grid"],
        "grid.linewidth": 0.7,
        "legend.frameon": False,
        "savefig.facecolor": th["bg"],
        "savefig.edgecolor": th["bg"],
    })


def clean_ax(ax: plt.Axes, th: dict[str, str], grid_axis: str = "x") -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(th["spine"])
    ax.spines["bottom"].set_color(th["spine"])
    ax.grid(True, axis=grid_axis, linestyle="-", alpha=0.8)
    ax.set_axisbelow(True)


def save_fig(fig: plt.Figure, out_path: Path, dpi: int = 190) -> None:
    fig.savefig(out_path, dpi=dpi, bbox_inches="tight", pad_inches=0.22)
    plt.close(fig)


# ---------------------------------------------------------------------
# Exp 1: Cast shadow pull (S1 - N2) vs. shading-on-the-ball (N2) + multi-light
# ---------------------------------------------------------------------
def plot_exp1(data: dict[str, Any], th: dict[str, str], out_path: Path) -> None:
    apply_style(th)
    models = sorted(data["models"], key=lambda m: m["s1_vs_n2"])
    n = len(models)
    y = np.arange(n)

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(12.6, 5.8), gridspec_kw={"width_ratios": [1.58, 1.0]}
    )
    fig.subplots_adjust(wspace=0.28, top=0.80, bottom=0.18)

    # Left: paired horizontal bars (coral = pure shadow pull, grey = shadow-off ball shading)
    h = 0.37
    s1n2 = [m["s1_vs_n2"] for m in models]
    n2 = [m["n2_slope_1d"] for m in models]
    ci_lo = [m["s1_vs_n2"] - m["s1_vs_n2_ci"][0] for m in models]
    ci_hi = [m["s1_vs_n2_ci"][1] - m["s1_vs_n2"] for m in models]

    ax1.barh(y + h / 2, s1n2, height=h, color=th["coral"], label="Pure cast-shadow pull: S1 - N2 (95% CI)")
    ax1.errorbar(
        s1n2, y + h / 2, xerr=[ci_lo, ci_hi],
        fmt="none", ecolor=th["text"], elinewidth=1.1, capsize=2.5, zorder=4
    )
    ax1.barh(y - h / 2, n2, height=h, color=th["grey"], alpha=0.85, label="Shadow-off ball-shading slope: N2")

    labels = []
    for m in models:
        fam = {"metric": "Metric", "relative": "Rel.", "diffusion": "Diff."}[m["family"]]
        labels.append(f"{m['label']}  ({fam})")
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels, fontsize=9.2)
    ax1.set_xlim(0, 1.30)
    ax1.set_xlabel("Depth slope per metre of shadow offset", fontsize=9.8, fontweight="bold")
    ax1.set_title("A. Pure cast shadow vs. shading on the ball", loc="left", fontsize=11, fontweight="bold", pad=26)
    clean_ax(ax1, th, "x")

    for i, m in enumerate(models):
        raw = m["s1_vs_n2"] + m["n2_slope_1d"]
        share = 100.0 * m["n2_slope_1d"] / raw if raw > 0 else 0.0
        txt_x = max(m["s1_vs_n2_ci"][1], m["n2_slope_1d"]) + 0.025
        note = f"+{rhu(m['s1_vs_n2'], 3)}  |  N2 {share:.0f}%"
        col = th["coral_dark"] if m["model"].startswith("da") else th["muted"]
        ax1.text(txt_x, i, note, va="center", ha="left", fontsize=8.1, color=col)

    ax1.legend(loc="lower left", bbox_to_anchor=(0.0, 1.01), ncol=2, fontsize=8.3, columnspacing=1.2)

    # Right: multi-light attenuation (S1 -> S2a -> S2b -> S2c) and soft shadow (S3_soft)
    conds = ["s1_vs_n2", "s2a", "s2b", "s2c", "s3_soft"]
    xlabels = ["S1\n(1 light)", "S2a\n(2 lights)", "S2b\n(3 lights)", "S2c\n(4 lights)", "S3 soft\n(28 deg)"]
    x = np.arange(len(conds))
    by_key = {m["model"]: m for m in data["models"]}

    highlight = [
        ("depthpro", "Depth Pro (Metric)", th["coral"], "o", 2.3),
        ("moge2", "MoGe-2 (Metric)", th["teal"], "s", 2.0),
        ("metric3d_vitl", "Metric3D v2 (Metric)", th["blue"], "^", 1.8),
        ("da2_small", "DA-V2-Small (Rel.)", th["amber"], "D", 1.8),
        ("marigold", "Marigold (Diff.)", th["grey"], "v", 1.8),
        ("da2_large", "DA-V2-Large (Rel.)", th["grey_light"], "P", 1.7),
    ]
    for key, lbl, col, mk, lw in highlight:
        m = by_key[key]
        vals = [m[c] for c in conds]
        ax2.plot(x[:4], vals[:4], color=col, marker=mk, linewidth=lw, markersize=5.5, label=lbl)
        ax2.plot([3, 4], [vals[3], vals[4]], color=col, linestyle=":", linewidth=1.3, alpha=0.8)
        ax2.scatter([4], [vals[4]], color=col, marker=mk, s=34, zorder=4)

    ax2.axvline(3.5, color=th["spine"], linestyle="--", linewidth=0.9)
    ax2.set_xticks(x)
    ax2.set_xticklabels(xlabels, fontsize=8.6)
    ax2.set_ylim(0, 1.02)
    ax2.set_ylabel("Pure cast-shadow pull (vs. N2)", fontsize=9.5, fontweight="bold")
    ax2.set_title("B. Multi-light attenuation and soft shadow", loc="left", fontsize=11, fontweight="bold", pad=26)
    clean_ax(ax2, th, "y")
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), fontsize=7.9, ncol=2, columnspacing=1.0)

    fig.suptitle(
        "Experiment 1: Cast shadows pull every model, while Depth Anything gets 43 to 75% from ball shading",
        fontsize=12.2, fontweight="bold", x=0.02, ha="left", y=0.97
    )
    save_fig(fig, out_path)


# ---------------------------------------------------------------------
# Exp 2: Corridors (Shadow off vs Shadow on, Brunswik & Thouless)
# ---------------------------------------------------------------------
def plot_exp2(data: dict[str, Any], th: dict[str, str], out_path: Path) -> None:
    apply_style(th)
    rows = sorted(data["corridors"], key=lambda r: r["shadow_on_R"])
    r_gt = data["R_GT"]
    y = np.arange(len(rows))

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(12.8, 4.9), gridspec_kw={"width_ratios": [1.65, 1.0]}
    )
    fig.subplots_adjust(wspace=0.28, top=0.77)

    ax1.axvline(1.0, color=th["grey"], linestyle=":", linewidth=1.1, label="Flat (R = 1.000, T = 0)")
    ax1.axvline(r_gt, color=th["teal"], linestyle="--", linewidth=1.6, label=f"True 3D ratio (R_GT = {r_gt:.3f}, T = 1.0)")

    for i, r in enumerate(rows):
        r_off, r_on = r["shadow_off_R"], r["shadow_on_R"]
        ax1.plot([r_off, r_on], [i, i], color=th["coral"], linewidth=2.6, alpha=0.75, zorder=2)
        ax1.scatter([r_off], [i], color=th["grey"], s=72, zorder=4, edgecolors=th["bg"], linewidths=0.8,
                    label="Shadow off (Exp 1 N2 control)" if i == 0 else None)
        ax1.scatter([r_on], [i], color=th["coral"], s=88, zorder=5, edgecolors=th["bg"], linewidths=0.8,
                    label="Shadow on (contact shadows)" if i == 0 else None)
        ax1.text(
            max(r_on, r_gt) + 0.045, i,
            f"Off: {rhu(r_off, 3)} (T={rhu(r['thouless_shadow_off'], 3)})   On: {rhu(r_on, 3)} ({rhu(r['pct_of_truth_shadow_on'], 1)}%, T={rhu(r['thouless_shadow_on'], 3)})",
            va="center", ha="left", fontsize=8.0, color=th["text"]
        )

    ax1.set_yticks(y)
    ax1.set_yticklabels([r["label"] for r in rows], fontsize=9.4, fontweight="bold")
    ax1.set_xlim(0.95, 3.28)
    ax1.set_xlabel("Predicted far-to-near depth ratio R  (d_far / d_near)", fontsize=9.6, fontweight="bold")
    ax1.set_title("A. Pooled 4-corridor depth ratio (Brunswik % and Thouless T)", loc="left", fontsize=10.8, fontweight="bold", pad=38)
    clean_ax(ax1, th, "x")
    ax1.legend(loc="lower left", bbox_to_anchor=(0.0, 1.01), ncol=2, fontsize=7.9, columnspacing=1.0)

    # Right: per-corridor breakdown for Depth Pro and MoGe-2 (shows glossy Oak/Terrazzo vs matte Concrete)
    corr_short = ["Oak\nparquet", "Travertine\ncourtyard", "Polished\nterrazzo", "Concrete\nloft"]
    by_m = {r["model"]: r for r in data["corridors"]}
    dp_off = [c["R_shadow_off"] for c in by_m["depthpro"]["per_corridor"]]
    dp_on = [c["R_shadow_on"] for c in by_m["depthpro"]["per_corridor"]]
    mg_off = [c["R_shadow_off"] for c in by_m["moge2"]["per_corridor"]]
    mg_on = [c["R_shadow_on"] for c in by_m["moge2"]["per_corridor"]]

    xc = np.arange(4)
    w = 0.19
    ax2.axhline(r_gt, color=th["teal"], linestyle="--", linewidth=1.3)
    ax2.axhline(1.0, color=th["grey"], linestyle=":", linewidth=1.0)
    ax2.bar(xc - 1.5 * w, dp_off, width=w, color=th["grey"], alpha=0.9, label="Depth Pro: shadow off")
    ax2.bar(xc - 0.5 * w, dp_on, width=w, color=th["coral"], label="Depth Pro: shadow on")
    ax2.bar(xc + 0.5 * w, mg_off, width=w, color=th["grey_light"], label="MoGe-2: shadow off")
    ax2.bar(xc + 1.5 * w, mg_on, width=w, color=th["coral_dark"], label="MoGe-2: shadow on")

    ax2.set_xticks(xc)
    ax2.set_xticklabels(corr_short, fontsize=8.5)
    ax2.set_ylim(0.9, 2.22)
    ax2.set_ylabel("Distance ratio R", fontsize=9.4, fontweight="bold")
    ax2.set_title("B. Per-corridor effect (glossy vs. matte floors)", loc="left", fontsize=10.8, fontweight="bold", pad=38)
    clean_ax(ax2, th, "y")
    ax2.legend(loc="lower left", bbox_to_anchor=(0.0, 1.01), fontsize=7.7, ncol=2, columnspacing=0.9)

    fig.suptitle(
        "Experiment 2: Contact shadows bring 5 of 6 models to 89.7 to 113.4% of true corridor depth",
        fontsize=12.0, fontweight="bold", x=0.02, ha="left", y=0.98
    )
    save_fig(fig, out_path)


# ---------------------------------------------------------------------
# Exp 3: 24-direction bump share + Overhead vs. Angled flip rescue
# ---------------------------------------------------------------------
def plot_exp3(data: dict[str, Any], th: dict[str, str], out_path: Path) -> None:
    apply_style(th)
    fp = data["footprint_models"]
    az = np.array(data["azimuths_deg"])
    split = data["local_tilt_vs_horizon_split"]

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(12.4, 5.4), gridspec_kw={"width_ratios": [1.05, 1.35]}
    )
    fig.subplots_adjust(wspace=0.28)

    # Left: 24-direction overhead bump-answer share (0 deg top -> 180 deg bottom)
    by_m = {m["model"]: m for m in fp}
    for m in fp:
        if m["pass_sphere_090"] and m["model"] not in ("da2_large", "da3mono_large", "moge2_normal", "da2_large_rotft"):
            ax1.plot(az, np.array(m["bump_share_24"]) * 100.0, color=th["grey_light"], linewidth=1.0, alpha=0.55)

    featured = [
        ("da2_large", "DA-V2-Large (phi0 = -7.6 deg)", th["coral"], "-", 2.5),
        ("da2_large_rotft", "DA-V2-L RotFT (phi0 = -5.1 deg)", th["coral_dark"], "--", 2.2),
        ("da3mono_large", "DA3-Mono-Large (phi0 = +5.1 deg)", th["amber"], "-", 2.0),
        ("moge2_normal", "MoGe-2 Normals (phi0 = +5.1 deg)", th["teal"], "-", 2.0),
    ]
    for key, lbl, col, ls, lw in featured:
        m = by_m[key]
        ax1.plot(az, np.array(m["bump_share_24"]) * 100.0, color=col, linestyle=ls, linewidth=lw, label=lbl)

    ax1.axvline(0, color=th["teal"], linestyle=":", linewidth=1.1)
    ax1.axvline(180, color=th["coral"], linestyle=":", linewidth=1.1)
    ax1.text(6, 5, "Top-lit (0 deg)", fontsize=8.0, color=th["teal"])
    ax1.text(184, 5, "Bottom-lit (180 deg)", fontsize=8.0, color=th["coral"])
    ax1.set_xticks([0, 90, 180, 270, 345])
    ax1.set_xticklabels(["0\n(top)", "90\n(right)", "180\n(bottom)", "270\n(left)", "345"], fontsize=8.6)
    ax1.set_ylim(0, 130)
    ax1.set_yticks([0, 20, 40, 60, 80, 100])
    ax1.set_xlabel("Bright-side direction in image (degrees)", fontsize=9.5, fontweight="bold")
    ax1.set_ylabel("Bump-answer share (%)", fontsize=9.5, fontweight="bold")
    ax1.set_title("A. Overhead 24-direction bump share (40 reliefs)", loc="left", fontsize=10.8, fontweight="bold", pad=10)
    clean_ax(ax1, th, "y")
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, 0.99), fontsize=7.9, ncol=1)

    # Right: Overhead 180-deg flip vs Upright Cropped Cam B vs Upright Full Cam B (10 sphere-pass base + mean + 3 RotFT)
    base10 = [by_m[k] for k in split["model_keys"]]
    base10.sort(key=lambda m: m["camA_flip180"])
    rotft3 = [by_m["da2_small_rotft"], by_m["da2_base_rotft"], by_m["da2_large_rotft"]]

    rows_lbl = [m["label"] for m in rotft3] + ["10-Model Base Mean"] + [m["label"] for m in base10]
    camA = [m["camA_flip180"] * 100.0 for m in rotft3] + [split["camA_rot180_pct"]] + [m["camA_flip180"] * 100.0 for m in base10]
    cropB = [m["camB_crop_front_vs_back_flip"] * 100.0 for m in rotft3] + [split["camB_crop_upright_front_vs_back_pct"]] + [m["camB_crop_front_vs_back_flip"] * 100.0 for m in base10]
    fullB = [m["camB_full_front_vs_back_flip"] * 100.0 for m in rotft3] + [split["camB_full_upright_front_vs_back_pct"]] + [m["camB_full_front_vs_back_flip"] * 100.0 for m in base10]

    y = np.arange(len(rows_lbl))
    bh = 0.26
    ax2.barh(y + bh, camA, height=bh, color=th["coral"], label="Overhead Cam A (180-deg turn)")
    ax2.barh(y, cropB, height=bh, color=th["grey"], label="Upright Cropped Cam B (no horizon)")
    ax2.barh(y - bh, fullB, height=bh, color=th["teal"], label="Upright Full Cam B (with horizon)")

    ax2.axhline(2.5, color=th["spine"], linestyle="--", linewidth=0.9)
    ax2.axhline(3.5, color=th["spine"], linestyle="--", linewidth=0.9)
    ax2.axhspan(2.5, 3.5, color=th["coral_soft"], alpha=0.55, zorder=0)

    ax2.set_yticks(y)
    ax2.set_yticklabels(rows_lbl, fontsize=8.6)
    ax2.get_yticklabels()[3].set_fontweight("bold")
    ax2.set_xlim(0, 96)
    ax2.set_xlabel("Polarity flip rate (%)", fontsize=9.5, fontweight="bold")
    ax2.set_title("B. Overhead flip vs. upright angled rescue (sphere-pass models)", loc="left", fontsize=10.8, fontweight="bold", pad=10)
    clean_ax(ax2, th, "x")
    ax2.legend(loc="lower right", fontsize=7.9)

    ax2.text(
        split["camA_rot180_pct"] + 1.8, 3,
        f"48.6% -> 21.3% -> 20.5%\n(97.3% tilt / 2.7% horizon)",
        va="center", ha="left", fontsize=8.0, fontweight="bold", color=th["coral_dark"]
    )

    fig.suptitle(
        "Experiment 3: Overhead light-from-above survives rotation training; angled surface tilt drives 97.3% of rescue",
        fontsize=11.8, fontweight="bold", x=0.02, ha="left", y=1.01
    )
    save_fig(fig, out_path)


# ---------------------------------------------------------------------
# Exp 4: Orbiting sun with 3 static poles (signed) + bare floor ticks
# ---------------------------------------------------------------------
def plot_exp4(data: dict[str, Any], th: dict[str, str], out_path: Path) -> None:
    apply_style(th)
    models = sorted(data["models"], key=lambda m: m["orbit_poles_pct"])
    n = len(models)
    y = np.arange(n)

    fig, ax = plt.subplots(figsize=(11.2, 5.6))

    ax.axvline(0.0, color=th["zero"], linestyle="-", linewidth=1.2, zorder=2)

    for i, m in enumerate(models):
        val = m["orbit_poles_pct"]
        lo, hi = m["orbit_poles_ci"]
        bare = m["orbit_bare_pct"]
        cat = m["sign_category"]
        if cat == "positive":
            col = th["coral"]
        elif cat == "negative":
            col = th["blue"]
        else:
            col = th["grey"]

        ax.barh(i, val, height=0.58, color=col, alpha=0.88, zorder=3)
        ax.errorbar(
            val, i, xerr=[[val - lo], [hi - val]],
            fmt="none", ecolor=th["text"], elinewidth=1.15, capsize=2.8, zorder=5
        )
        # Bare floor tick marker + faint connector showing pole shift
        ax.plot([val, bare], [i, i], color=th["muted"], linestyle=":", linewidth=1.0, zorder=2)
        ax.scatter(
            [bare], [i], marker="D", s=44, facecolors=th["bg"], edgecolors=th["text"],
            linewidths=1.4, zorder=6
        )

        # Direct label
        if val >= 0:
            x_txt = max(hi, bare) + 2.5
            ha = "left"
        else:
            x_txt = min(lo, bare) - 2.5
            ha = "right"
        ax.text(x_txt, i, f"{rhu_signed(val, 1)}%  (bare {rhu_signed(bare, 1)}%)", va="center", ha=ha, fontsize=8.2, color=th["text"])

    ylabels = []
    for m in models:
        tag = " [Video]" if m["is_video"] else ""
        star = "*" if m["key"] == "depthcrafter" else ""
        ylabels.append(f"{m['label']}{star}{tag}")
    ax.set_yticks(y)
    ax.set_yticklabels(ylabels, fontsize=9.1)
    ax.set_xlim(-92, 148)
    ax.set_xlabel("Signed apparent ball motion as % of real-motion gain G  (95% bootstrap CI)", fontsize=9.8, fontweight="bold")
    ax.set_title(
        "Experiment 4: Orbiting sun with 3 static poles vs. bare floor (poles shift drift down in 14 of 14 models)",
        loc="left", fontsize=11.4, fontweight="bold", pad=12
    )
    clean_ax(ax, th, "x")

    handles = [
        mpatches.Patch(color=th["coral"], label="Positive drift (7 models, CI > 0)"),
        mpatches.Patch(color=th["grey"], label="Near zero (4 models, CI crosses 0)"),
        mpatches.Patch(color=th["blue"], label="Negative reversal (3 models, CI < 0)"),
        plt.Line2D([0], [0], marker="D", color="none", markerfacecolor=th["bg"], markeredgecolor=th["text"],
                   markeredgewidth=1.4, markersize=6.5, label="Bare floor (no poles)"),
    ]
    ax.legend(handles=handles, loc="lower right", fontsize=8.3)

    vs = data["video_vs_single_frame"]
    ax.text(
        -88, 10.7,
        f"Video (n={vs['n_video']}):\n  signed {rhu_signed(vs['video_signed_mean_pct'], 1)}%, abs {rhu(vs['video_abs_mean_pct'], 1)}%\n"
        f"Single-frame (n={vs['n_single_frame']}):\n  signed {rhu_signed(vs['single_frame_signed_mean_pct'], 1)}%, abs {rhu(vs['single_frame_abs_mean_pct'], 1)}%\n"
        f"*DepthCrafter gain G = 0.486",
        fontsize=8.1, color=th["muted"],
        bbox=dict(boxstyle="round,pad=0.45", facecolor=th["panel"], edgecolor=th["spine"], linewidth=0.8)
    )
    save_fig(fig, out_path)


# ---------------------------------------------------------------------
# Exp 5: Shadow vs. size cue weights + 4-world heatmap
# ---------------------------------------------------------------------
def plot_exp5(data: dict[str, Any], th: dict[str, str], out_path: Path) -> None:
    apply_style(th)
    models = sorted(data["models"], key=lambda m: m["bA"])
    n = len(models)
    y = np.arange(n)

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(12.4, 5.8), gridspec_kw={"width_ratios": [1.35, 1.0]}
    )
    fig.subplots_adjust(wspace=0.14)

    # Left: diverging bars for shadow bA (coral) and size bB (grey/blue)
    bA = [m["bA"] for m in models]
    bB = [m["bB"] for m in models]
    a_lo = [m["bA"] - m["bA_ci"][0] for m in models]
    a_hi = [m["bA_ci"][1] - m["bA"] for m in models]
    b_lo = [m["bB"] - m["bB_ci"][0] for m in models]
    b_hi = [m["bB_ci"][1] - m["bB"] for m in models]

    ax1.axvline(0.0, color=th["zero"], linewidth=1.1)
    ax1.barh(y, bA, height=0.58, color=th["coral"], label="Shadow pull b_A (receding shadow)")
    ax1.errorbar(bA, y, xerr=[a_lo, a_hi], fmt="none", ecolor=th["text"], elinewidth=1.0, capsize=2.2, zorder=4)
    ax1.barh(y, bB, height=0.58, color=th["grey"], alpha=0.88, label="Size opposition b_B (growing ball)")
    ax1.errorbar(bB, y, xerr=[b_lo, b_hi], fmt="none", ecolor=th["text"], elinewidth=1.0, capsize=2.2, zorder=4)

    ylabels = [f"{m['label']}{' *' if m['holm_sig_bA'] else ''}" for m in models]
    ax1.set_yticks(y)
    ax1.set_yticklabels(ylabels, fontsize=9.0)
    ax1.set_xlim(-0.55, 1.52)
    ax1.set_xlabel("Normalized depth contrast at conflict cell (v = 1, size = +1)", fontsize=9.4, fontweight="bold")
    ax1.set_title("A. Pooled shadow (b_A) and size (b_B) effects", loc="left", fontsize=10.8, fontweight="bold", pad=10)
    clean_ax(ax1, th, "x")
    ax1.legend(loc="lower right", fontsize=8.2)

    for i, m in enumerate(models):
        ax1.text(m["bA_ci"][1] + 0.025, i, f"+{m['bA']:.3f}", va="center", ha="left", fontsize=8.0, color=th["coral_dark"])

    # Right: 14 x 4 heatmap of per-world shadow effect bA
    worlds = ["E1", "E2", "E3", "E4"]
    wlabels = ["E1\nRoom\n(20)", "E2\nLawn\n(12)", "E3\nWood\n(12)", "E4\nCobble\n(8)"]
    mat = np.array([[m["by_world_bA"][w] for w in worlds] for m in models])

    cmap = plt.cm.OrRd if th["bg"] == "#FFFFFF" else plt.cm.magma
    vmax = 1.65
    vmin = -0.25
    im = ax2.imshow(mat, aspect="auto", cmap=cmap, vmin=vmin, vmax=vmax, origin="lower")

    for r in range(n):
        for c in range(4):
            val = mat[r, c]
            norm_v = (val - vmin) / (vmax - vmin)
            if th["bg"] == "#FFFFFF":
                tc = "#FFFFFF" if norm_v > 0.58 else "#1F2328"
            else:
                tc = "#0D1117" if norm_v > 0.62 else "#E6EDF3"
            ax2.text(c, r, f"{val:+.2f}", ha="center", va="center", fontsize=8.2, fontweight="bold", color=tc)

    ax2.set_xticks(np.arange(4))
    ax2.set_xticklabels(wlabels, fontsize=8.5)
    ax2.set_yticks(y)
    ax2.set_yticklabels([""] * n)
    ax2.tick_params(axis="y", length=0)
    for sp in ax2.spines.values():
        sp.set_color(th["spine"])
    ax2.set_title("B. Shadow pull b_A by world (* Holm p < 0.05)", loc="left", fontsize=10.8, fontweight="bold", pad=10)

    fig.suptitle(
        "Experiment 5: All 14 models follow shadow and size, while shadow weight varies across worlds in 12 of 14",
        fontsize=11.8, fontweight="bold", x=0.02, ha="left", y=1.01
    )
    save_fig(fig, out_path)


# ---------------------------------------------------------------------
# Model-by-model at-a-glance scorecard matrix (all 21 checkpoints)
# ---------------------------------------------------------------------
def plot_model_matrix(
    roster: dict[str, Any],
    e1: dict[str, Any],
    e2: dict[str, Any],
    e3: dict[str, Any],
    e4: dict[str, Any],
    e5: dict[str, Any],
    th: dict[str, str],
    out_path: Path,
) -> None:
    apply_style(th)
    m1 = {m["model"]: m for m in e1["models"]}
    m2 = {m["model"]: m for m in e2["corridors"]}
    m3 = {m["model"]: m for m in e3["footprint_models"]}
    m4 = {m["key"]: m for m in e4["models"]}
    m5 = {m["model"]: m for m in e5["models"]}

    cols = [
        "Exp 1\nPure Shadow\n(S1 - N2)",
        "Exp 1\nBall Shading\n(N2 slope)",
        "Exp 2\nCorridor On\n(Brunswik / T)",
        "Exp 3\nOverhead Flip\n(180 deg)",
        "Exp 3\nAngled Crop\n(front/back)",
        "Exp 4\nOrbit + Poles\n(% of G)",
        "Exp 5\nShadow b_A\n(world var.)",
    ]
    fam_tag = {
        "metric": "Metric",
        "relative": "Relative",
        "diffusion": "Diffusion",
        "video": "Video Rel.",
        "video_relative": "Video Rel.",
        "video_diffusion": "Video Diff.",
        "normal": "Normal",
        "diffusion_normal": "Diff. Norm.",
        "finetuned": "RotFT",
    }

    rows = roster["models"]
    nrows = len(rows)
    ncols = len(cols)

    fig, ax = plt.subplots(figsize=(13.8, 9.8))
    ax.set_xlim(0, ncols + 2.45)
    ax.set_ylim(-1.05, nrows + 1.55)
    ax.axis("off")

    x0 = 2.45
    # Column headers
    ax.text(0.05, nrows + 0.78, "Checkpoint (Family)", va="center", ha="left", fontsize=9.4, fontweight="bold", color=th["text"])
    for c, title in enumerate(cols):
        ax.text(x0 + c + 0.5, nrows + 0.78, title, va="center", ha="center", fontsize=8.5, fontweight="bold", color=th["text"])

    ax.plot([0, ncols + x0], [nrows + 0.08, nrows + 0.08], color=th["spine"], linewidth=1.2)

    for idx, r in enumerate(rows):
        y = nrows - 1 - idx
        k = r["key"]
        label = r["label"]
        fam = fam_tag.get(r["family"], r["family"])
        ax.text(0.05, y + 0.5, f"{r['idx']:2d}. {label}", va="center", ha="left", fontsize=8.7, fontweight="bold", color=th["text"])
        ax.text(2.38, y + 0.5, fam, va="center", ha="right", fontsize=7.8, color=th["muted"])

        cells: list[tuple[str, str]] = []  # (text, tone: good | warn | bad | na)

        # Col 0: Exp 1 S1 - N2
        if k in m1:
            v = m1[k]["s1_vs_n2"]
            tone = "good" if v >= 0.50 else ("warn" if v >= 0.35 else "bad")
            cells.append((f"+{rhu(v, 3)}", tone))
        else:
            cells.append(("--", "na"))

        # Col 1: Exp 1 N2 slope
        if k in m1:
            v = m1[k]["n2_slope_1d"]
            tone = "good" if v < 0.20 else ("warn" if v < 0.45 else "bad")
            cells.append((f"+{rhu(v, 3)}", tone))
        else:
            cells.append(("--", "na"))

        # Col 2: Exp 2 shadow on
        if k in m2:
            pct = m2[k]["pct_of_truth_shadow_on"]
            t_val = m2[k]["thouless_shadow_on"]
            tone = "good" if 85.0 <= pct <= 115.0 else "warn"
            cells.append((f"{rhu(pct, 1)}% / {rhu(t_val, 2)}", tone))
        else:
            cells.append(("--", "na"))

        # Col 3: Exp 3 overhead flip (coloured by prior, not flip rate alone)
        if k in m3:
            fl = m3[k]["camA_flip180"] * 100.0
            sp = m3[k]["pass_sphere_090"]
            r2 = m3[k]["r2_cosine"]
            gap_pp = (m3[k]["bump_share_at_0_deg"] - m3[k]["bump_share_at_180_deg"]) * 100.0
            if not sp:
                cells.append((f"{rhu(fl, 1)}% (F)", "bad"))
            elif r2 < 0.7:
                cells.append((f"{rhu(fl, 1)}%\nno clear prior", "warn"))
            elif gap_pp < 30.0:
                cells.append((f"{rhu(fl, 1)}%\nweak prior", "warn"))
            else:
                tone = "bad" if fl >= 55.0 else ("warn" if fl >= 35.0 else "good")
                cells.append((f"{rhu(fl, 1)}%", tone))
        else:
            cells.append(("--", "na"))

        # Col 4: Exp 3 angled crop flip
        if k in m3:
            fl = m3[k]["camB_crop_front_vs_back_flip"] * 100.0
            tone = "good" if fl <= 15.0 else ("warn" if fl <= 30.0 else "bad")
            cells.append((f"{rhu(fl, 1)}%", tone))
        else:
            cells.append(("--", "na"))

        # Col 5: Exp 4 orbiting sun + 3 poles
        if k in m4:
            v = m4[k]["orbit_poles_pct"]
            cat = m4[k]["sign_category"]
            tone = "good" if cat == "near_zero" else ("warn" if abs(v) <= 25.0 else "bad")
            cells.append((f"{rhu_signed(v, 1)}%", tone))
        else:
            cells.append(("--", "na"))

        # Col 6: Exp 5 shadow bA & world invariance
        if k in m5:
            v = m5[k]["bA"]
            sig = m5[k]["holm_sig_bA"]
            tone = "good" if not sig else "bad"
            cells.append((f"+{rhu(v, 2)} ({'varies' if sig else 'stable'})", tone))
        else:
            cells.append(("--", "na"))

        tone_bg = {
            "good": th["teal_soft"],
            "warn": th["amber_soft"],
            "bad": th["coral_soft"],
            "na": th["grey_soft"],
        }
        tone_fg = {
            "good": th["teal"],
            "warn": th["amber"],
            "bad": th["coral_dark"],
            "na": th["muted"],
        }

        for c, (txt, tone) in enumerate(cells):
            rect = mpatches.FancyBboxPatch(
                (x0 + c + 0.06, y + 0.10), 0.88, 0.80,
                boxstyle="round,pad=0.02,rounding_size=0.08",
                facecolor=tone_bg[tone], edgecolor=th["spine"], linewidth=0.55
            )
            ax.add_patch(rect)
            if "\n" in txt:
                top_line, sub_line = txt.split("\n", 1)
                ax.text(
                    x0 + c + 0.5, y + 0.64, top_line, va="center", ha="center",
                    fontsize=7.9, fontweight="bold", color=tone_fg[tone]
                )
                ax.text(
                    x0 + c + 0.5, y + 0.31, sub_line, va="center", ha="center",
                    fontsize=6.5, fontweight="normal", color=tone_fg[tone]
                )
            else:
                ax.text(
                    x0 + c + 0.5, y + 0.5, txt, va="center", ha="center",
                    fontsize=8.1, fontweight="bold" if tone != "na" else "normal",
                    color=tone_fg[tone]
                )

    legend_handles = [
        mpatches.Patch(facecolor=th["teal_soft"], edgecolor=th["teal"], label="Closer to 3D geometry / control"),
        mpatches.Patch(facecolor=th["amber_soft"], edgecolor=th["amber"], label="Mixed / weak / no clear prior"),
        mpatches.Patch(facecolor=th["coral_soft"], edgecolor=th["coral"], label="Strong 2D shortcut, bias, or sphere fail (F)"),
        mpatches.Patch(facecolor=th["grey_soft"], edgecolor=th["spine"], label="Not evaluated in this experiment"),
    ]
    ax.legend(handles=legend_handles, loc="lower center", bbox_to_anchor=(0.55, 0.015), ncol=4, fontsize=8.3)
    ax.text(
        (ncols + x0) / 2.0, -0.78,
        "Exp 3 overhead column is coloured by prior: (F) sphere fail = red; cosine R^2 < 0.7 = amber (no clear prior); "
        "0-180 deg bump gap < 30 pp = amber (weak prior); >= 55% flip = red (strong top-light prior).",
        va="center", ha="center", fontsize=7.9, color=th["muted"]
    )
    ax.set_title(
        "Model-by-model scorecard across all 21 checkpoints (computed from results/*_final.json)",
        loc="left", fontsize=12.0, fontweight="bold", pad=12, color=th["text"]
    )
    save_fig(fig, out_path, dpi=180)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate light and dark README figures from results/*_final.json.")
    parser.add_argument("--results-dir", default=str(Path(__file__).resolve().parent.parent / "results"))
    parser.add_argument("--out-dir", default=str(Path(__file__).resolve().parent.parent / "docs" / "readme"))
    args = parser.parse_args()

    res_dir = Path(args.results_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    e1 = json.loads((res_dir / "exp1_cast_shadows_final.json").read_text(encoding="utf-8"))
    e2 = json.loads((res_dir / "exp2_corridors_final.json").read_text(encoding="utf-8"))
    e3 = json.loads((res_dir / "exp3_light_from_above_final.json").read_text(encoding="utf-8"))
    e4 = json.loads((res_dir / "exp4_moving_light_final.json").read_text(encoding="utf-8"))
    e5 = json.loads((res_dir / "exp5_shadow_vs_size_final.json").read_text(encoding="utf-8"))
    roster = json.loads((res_dir / "models_21_roster_final.json").read_text(encoding="utf-8"))

    for mode, th in THEMES.items():
        plot_exp1(e1, th, out_dir / f"fig_exp1_{mode}.png")
        plot_exp2(e2, th, out_dir / f"fig_exp2_{mode}.png")
        plot_exp3(e3, th, out_dir / f"fig_exp3_{mode}.png")
        plot_exp4(e4, th, out_dir / f"fig_exp4_{mode}.png")
        plot_exp5(e5, th, out_dir / f"fig_exp5_{mode}.png")
        plot_model_matrix(roster, e1, e2, e3, e4, e5, th, out_dir / f"fig_model_matrix_{mode}.png")
        print(f"[OK] Generated 6 {mode}-mode figures in {out_dir}")


if __name__ == "__main__":
    main()
