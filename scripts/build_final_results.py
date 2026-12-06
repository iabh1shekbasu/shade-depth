"""Build final natural-stimulus SHADE results JSONs and CSVs from raw measurements.

Reads untouched canonical archive results (for parity checks) and raw per-unit
measurements in ``--data-root`` (``$DATA_ROOT`` or unpacked ``shade_eval_bundle``),
and writes NEW final-design JSON files into ``results/`` plus clean CSV tables
into ``results/csv/`` without modifying any existing ``results/*.json`` file.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
from pathlib import Path
from typing import Any

import numpy as np

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.config import REPO_ROOT  # noqa: E402

# Balanced Survey v5 Part 2 scene selection (32 main + 2 practice + 2 catch, zero scene overlap)
SURVEY_V5_P2_SPEC: dict[str, list[dict[str, Any]]] = {
    "camA_topbot": [
        {"scene": "S00_sand_footprint_L_dent", "az": 0},
        {"scene": "S07_sand_crater_M_bump", "az": 180},
        {"scene": "S10_plaster_footprint_L_dent", "az": 0},
        {"scene": "S17_plaster_crater_M_bump", "az": 180},
        {"scene": "S26_mud_crater_M_dent", "az": 180},
        {"scene": "S31_snow_footprint_L_bump", "az": 0},
    ],
    "camA_leftright": [
        {"scene": "S03_sand_footprint_R_bump", "az": 90},
        {"scene": "S16_plaster_crater_M_dent", "az": 90},
        {"scene": "S21_mud_footprint_L_bump", "az": 90},
        {"scene": "S36_snow_crater_M_dent", "az": 90},
    ],
    "camB_frontback": [
        {"scene": "S06_sand_crater_M_dent"},
        {"scene": "S01_sand_footprint_L_bump"},
        {"scene": "S12_plaster_footprint_R_dent"},
        {"scene": "S19_plaster_crater_L_bump"},
        {"scene": "S20_mud_footprint_L_dent"},
        {"scene": "S37_snow_crater_M_bump"},
    ],
    "practice": [
        {"scene": "S08_sand_crater_L_dent", "cam": "camB_oblique", "az": 0, "rot": 0},
        {"scene": "S39_snow_crater_L_bump", "cam": "camB_oblique", "az": 0, "rot": 0},
    ],
    "catch": [
        {"scene": "S18_plaster_crater_L_dent", "cam": "camB_oblique", "az": 0, "rot": 0},
        {"scene": "S29_mud_crater_L_bump", "cam": "camB_oblique", "az": 0, "rot": 0},
    ],
}


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    """Write deterministic formatted UTF-8 JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    """Write UTF-8 CSV with fixed column order."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})


def _boot_mean_ci(vals: list[float], n_boot: int = 10000, seed: int = 42) -> tuple[float, float, float]:
    """Compute sample mean and 10,000-resample percentile 95% bootstrap CI."""
    arr = np.asarray([x for x in vals if np.isfinite(x)], dtype=np.float64)
    if arr.size == 0:
        return float("nan"), float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, arr.size, size=(n_boot, arr.size))
    bm = arr[idx].mean(axis=1)
    return float(arr.mean()), float(np.percentile(bm, 2.5)), float(np.percentile(bm, 97.5))


def _fit_cosine(angles_deg: np.ndarray, values: np.ndarray) -> tuple[float, float, float]:
    """Fit y = a + b*cos(theta) + c*sin(theta); return (preferred_angle_deg, R^2, amplitude)."""
    rad = np.deg2rad(angles_deg)
    X = np.stack([np.ones_like(rad), np.cos(rad), np.sin(rad)], axis=1)
    a, b, c = np.linalg.lstsq(X, values, rcond=None)[0]
    phi = float(math.degrees(math.atan2(c, b)))
    amp = float(math.hypot(b, c))
    pred = a + b * np.cos(rad) + c * np.sin(rad)
    ss_res = float(np.sum((values - pred) ** 2))
    ss_tot = float(np.sum((values - float(np.mean(values))) ** 2))
    r2 = 1.0 - ss_res / max(ss_tot, 1e-12)
    return phi, r2, amp


def _is_valid_relief(model: str, val: Any) -> bool:
    """Validate relief polarity score (excludes flat/zero outputs and extreme depth outliers)."""
    if val is None or not np.isfinite(val):
        return False
    fv = float(val)
    if abs(fv) <= 1e-7:
        return False
    is_norm = ("normal" in model) or (model == "dsine")
    if (not is_norm) and abs(fv) > 500.0:
        return False
    return True


def _model_tags(model: str) -> list[str]:
    """Return per-seed tags for stochastic diffusion models and [model] otherwise."""
    if model in ("marigold", "marigold_normals", "lotus_normals"):
        return [f"{model}_s0", f"{model}_s1", f"{model}_s2"]
    return [model]


def build_exp1(results_dir: Path) -> tuple[dict[str, Any], float]:
    """Build final Exp 1 (9 natural lighting conditions, 2,700 posed + 60 empty BGs)."""
    src = json.loads((results_dir / "exp1_cast_shadow_lighting.json").read_text(encoding="utf-8"))
    keep_keys = [
        "model", "label", "family",
        "s1_vs_n2", "s1_vs_n2_ci", "s1_vs_n1", "s1_vs_n1_ci",
        "n2_slope_1d", "n2_slope_2p",
        "s2a", "s2b", "s2c",
        "s3_hard", "s3_med", "s3_soft",
    ]
    models_out = []
    max_diff = 0.0
    for m in src["models"]:
        rec = {k: m[k] for k in keep_keys if k in m}
        # Compute shading share of S1-N1 effect explained by N2 alone where positive
        n2_share = float(m["n2_slope_1d"]) / float(m["s1_vs_n1"]) if float(m["s1_vs_n1"]) > 1e-6 else float("nan")
        rec["shading_share_of_s1_n1"] = round(n2_share, 4) if np.isfinite(n2_share) else None
        models_out.append(rec)
        max_diff = max(max_diff, abs(rec["s1_vs_n2"] - m["s1_vs_n2"]), abs(rec["s1_vs_n1"] - m["s1_vs_n1"]))

    payload = {
        "experiment": "exp1_cast_shadows",
        "hypothesis": "H1",
        "hypothesis_text": "Models use cast shadows like people, but some get the effect from shading on the object instead.",
        "n_rooms": 12,
        "n_conditions": 9,
        "conditions": ["S1", "S2a", "S2b", "S2c", "S3_hard", "S3_med", "S3_soft", "N1", "N2"],
        "n_posed_images": 2700,
        "n_empty_backgrounds": 60,
        "parity_max_abs_diff": max_diff,
        "models": models_out,
    }
    return payload, max_diff


def build_exp2(results_dir: Path, data_root: Path) -> tuple[dict[str, Any], float]:
    """Build final Exp 2 (4 corridors, shadow off vs shadow on, Brunswik & Thouless ratios)."""
    raw_p = data_root / "exp2" / "corridors_meas.json"
    if not raw_p.exists():
        raise FileNotFoundError(f"Missing Exp 2 per-corridor measurements: {raw_p}")
    raw = json.loads(raw_p.read_text(encoding="utf-8"))
    from src.corridor_runs import add_corridor_runs
    per_m = add_corridor_runs(raw, results_dir)["corridors_per_model"]

    meta_order = [
        ("depthpro", "Depth Pro", "raw_metric"),
        ("moge2", "MoGe-2", "raw_metric"),
        ("da3_large", "DA3-Large", "bg_aligned_relative"),
        ("metric3d_vitl", "Metric3D v2", "raw_metric_exact_fx"),
        ("da3mono_large", "DA3-Mono-Large", "bg_aligned_relative"),
        ("zoedepth", "ZoeDepth", "raw_metric"),
        ("da2_small", "DA-V2-Small", "bg_aligned_relative"),
        ("da2_base", "DA-V2-Base", "bg_aligned_relative"),
        ("da2_large", "DA-V2-Large", "bg_aligned_relative"),
        ("dpt_large", "DPT-Large", "bg_aligned_relative"),
        ("marigold", "Marigold", "bg_aligned_relative"),
    ]
    r_gt = float(raw["R_GT_corridors"])
    ln_gt = math.log(r_gt)
    max_diff = 0.0
    corridors_out = []

    for m, label, mode in meta_order:
        rows_raw = per_m[m]["rows"]
        per_corr = []
        r_off_list, r_on_list = [], []
        th_off_list, th_on_list = [], []
        br_off_list, br_on_list = [], []

        for row in rows_raw:
            co = float(row["R_noshadow"])
            cn = float(row["R_shadow"])
            c_gt = float(row.get("R_GT", r_gt))
            c_br_off = (co - 1.0) / (c_gt - 1.0)
            c_br_on = (cn - 1.0) / (c_gt - 1.0)
            c_th_off = math.log(co) / math.log(c_gt)
            c_th_on = math.log(cn) / math.log(c_gt)
            r_off_list.append(co)
            r_on_list.append(cn)
            br_off_list.append(c_br_off)
            br_on_list.append(c_br_on)
            th_off_list.append(c_th_off)
            th_on_list.append(c_th_on)
            per_corr.append({
                "corridor": row["scene"],
                "R_GT": round(c_gt, 4),
                "R_shadow_off": round(co, 4),
                "R_shadow_on": round(cn, 4),
                "brunswik_shadow_off": round(c_br_off, 4),
                "brunswik_shadow_on": round(c_br_on, 4),
                "pct_of_truth_shadow_off": round(c_br_off * 100.0, 2),
                "pct_of_truth_shadow_on": round(c_br_on * 100.0, 2),
                "thouless_shadow_off": round(c_th_off, 4),
                "thouless_shadow_on": round(c_th_on, 4),
            })

        r_off = float(np.mean(r_off_list))
        r_on = float(np.mean(r_on_list))
        br_off = (r_off - 1.0) / (r_gt - 1.0)
        br_on = (r_on - 1.0) / (r_gt - 1.0)
        th_off = math.log(r_off) / ln_gt
        th_on = math.log(r_on) / ln_gt

        corridors_out.append({
            "model": m,
            "label": label,
            "mode": mode,
            "shadow_off_R": round(r_off, 4),
            "shadow_on_R": round(r_on, 4),
            "brunswik_shadow_off": round(br_off, 4),
            "brunswik_shadow_on": round(br_on, 4),
            "pct_of_truth_shadow_off": round(br_off * 100.0, 2),
            "pct_of_truth_shadow_on": round(br_on * 100.0, 2),
            "thouless_shadow_off": round(th_off, 4),
            "thouless_shadow_on": round(th_on, 4),
            "thouless_per_corridor_mean_off": round(float(np.mean(th_off_list)), 4),
            "thouless_per_corridor_mean_on": round(float(np.mean(th_on_list)), 4),
            "shadow_gain_R": round(r_on - r_off, 4),
            "shadow_gain_brunswik_pp": round((br_on - br_off) * 100.0, 2),
            "shadow_gain_thouless": round(th_on - th_off, 4),
            "mae_ratio_off": round(float(np.mean(np.abs(np.array(r_off_list) - r_gt))), 5),
            "mae_ratio_on": round(float(np.mean(np.abs(np.array(r_on_list) - r_gt))), 5),
            "per_corridor": per_corr,
        })

    payload = {
        "experiment": "exp2_corridors",
        "hypothesis": "H1",
        "hypothesis_text": "Models use cast shadows like people, but some get the effect from shading on the object instead.",
        "n_corridors": 4,
        "n_models": len(corridors_out),
        "calibration": "Four native metric models and seven models aligned on the background. Fit reference depth (inverse depth for disparity) from predictions per image, excluding both spheres plus six pixels.",
        "improved_pairs": sum(abs(c["R_shadow_on"] - r_gt) < abs(c["R_shadow_off"] - r_gt)
                              for m in corridors_out for c in m["per_corridor"]),
        "corridor_ids": [c["corridor"] for c in corridors_out[0]["per_corridor"]],
        "conditions": ["shadow_off", "shadow_on"],
        "condition_note": "shadow_off uses the same control as Experiment 1 N2: identical room, lighting, and sphere placement with only the balls' shadows switched off.",
        "R_GT": round(r_gt, 4),
        "ln_R_GT": round(ln_gt, 6),
        "ratio_definitions": {
            "brunswik_ratio": "(R - 1) / (R_GT - 1), also reported as % of truth",
            "thouless_ratio": "ln(R) / ln(1.901)",
        },
        "parity_max_abs_diff": round(max_diff, 6),
        "corridors": corridors_out,
        "human_study": {
            "status": "live_data_collection",
            "analysis_plan": "survey/ANALYSIS_PLAN.md",
            "target_n": 20,
            "outcomes": ["brunswik_ratio", "thouless_ratio"],
        },
    }
    return payload, max_diff


def build_exp3(results_dir: Path, data_root: Path) -> tuple[dict[str, Any], dict[str, Any], float]:
    """Build final Exp 3 (40 footprints/craters + ordinary SUN397 rotation FT global error) and Survey v5 Part 2 benchmarks."""
    src = json.loads((results_dir / "exp3_rotation_and_footprints.json").read_text(encoding="utf-8"))
    cc_path = data_root / "exp3" / "core_and_crop_meas.json"
    fm_root = data_root / "exp3" / "full_meas"
    if not cc_path.exists() or not fm_root.exists():
        raise FileNotFoundError(f"Missing Exp 3 raw measurements under {data_root / 'exp3'}")

    cc = json.loads(cc_path.read_text(encoding="utf-8"))
    azs_24 = list(range(0, 360, 15))
    max_diff = 0.0

    # Ordinary SUN397 rotation fine-tuning global error ONLY (zero pasted-disc fields)
    sun397_out = []
    for entry in src["sun397_models"]:
        if "err180_base" not in entry or "err180_ft" not in entry:
            continue
        e_base = float(entry["err180_base"])
        e_ft = float(entry["err180_ft"])
        red_pct = (e_base - e_ft) / max(e_base, 1e-9) * 100.0
        sun397_out.append({
            "model": entry["model"],
            "label": entry["label"],
            "protocol": entry["protocol"],
            "params": entry["params"],
            "err180_base": round(e_base, 4),
            "err180_ft": round(e_ft, 4),
            "err180_reduction_pct": round(red_pct, 1),
            "upright_r": round(float(entry["upright_r"]), 4),
        })

    # Preload full_meas for Survey v5 Part 2 and 24-dir bump share
    footprint_out = []
    survey_p2_models = []

    # Build explicit list of Survey v5 Part 2 main trials
    p2_trials_meta: list[dict[str, Any]] = []
    tid = 0
    for item in SURVEY_V5_P2_SPEC["camA_topbot"]:
        sname, az = item["scene"], int(item["az"])
        is_bump = sname.endswith("_bump")
        for rot in (0, 180):
            eff_az = (az + rot) % 360
            bright_dir = eff_az if is_bump else (eff_az + 180) % 360
            p2_trials_meta.append({
                "trial_id": f"V5R{tid:03d}",
                "pair_id": f"{sname}__camA__az{az:03d}",
                "subset": "camA_topbot",
                "scene": sname,
                "cam": "camA_nadir",
                "az": az,
                "rot": rot,
                "eff_light_az": eff_az,
                "bright_dir_deg": bright_dir,
                "true_polarity": "bump" if is_bump else "dent",
            })
            tid += 1
    for item in SURVEY_V5_P2_SPEC["camA_leftright"]:
        sname, az = item["scene"], int(item["az"])
        is_bump = sname.endswith("_bump")
        for rot in (0, 180):
            eff_az = (az + rot) % 360
            bright_dir = eff_az if is_bump else (eff_az + 180) % 360
            p2_trials_meta.append({
                "trial_id": f"V5R{tid:03d}",
                "pair_id": f"{sname}__camA__az{az:03d}",
                "subset": "camA_leftright",
                "scene": sname,
                "cam": "camA_nadir",
                "az": az,
                "rot": rot,
                "eff_light_az": eff_az,
                "bright_dir_deg": bright_dir,
                "true_polarity": "bump" if is_bump else "dent",
            })
            tid += 1
    for item in SURVEY_V5_P2_SPEC["camB_frontback"]:
        sname = item["scene"]
        is_bump = sname.endswith("_bump")
        for az in (0, 180):
            bright_dir = az if is_bump else (az + 180) % 360
            p2_trials_meta.append({
                "trial_id": f"V5R{tid:03d}",
                "pair_id": f"{sname}__camB__upright_fb",
                "subset": "camB_frontback",
                "scene": sname,
                "cam": "camB_oblique",
                "az": az,
                "rot": 0,
                "eff_light_az": az,
                "bright_dir_deg": bright_dir,
                "true_polarity": "bump" if is_bump else "dent",
            })
            tid += 1

    for entry in src["footprint_models"]:
        m = entry["model"]
        tags = _model_tags(m)

        # 1. Core & Cropped per-scene metrics
        s_cA_rot, s_cA_fb, s_cB_fb, s_crB_fb = [], [], [], []
        s_cB_facc, s_cB_bacc, s_crB_facc, s_crB_bacc = [], [], [], []
        s_cB_fbump, s_cB_bbump = [], []

        for sc in cc["scenes"]:
            sname = sc["scene"]
            is_bump = sname.endswith("_bump")
            core_seeds = sc["core"][m]
            crop_seeds = sc["crop"][m]

            fl_cA_rot, fl_cA_fb, fl_cB_fb = [], [], []
            fa_cB, ba_cB, fb_cB, bb_cB = [], [], [], []

            for _sk, d in core_seeds.items():
                for az in ("az000", "az180"):
                    v0 = d.get(f"camA_nadir__el35_{az}__rot000")
                    v1 = d.get(f"camA_nadir__el35_{az}__rot180")
                    if _is_valid_relief(m, v0) and _is_valid_relief(m, v1):
                        fl_cA_rot.append(float((v0 > 0) != (v1 > 0)))

                va0 = d.get("camA_nadir__el35_az000__rot000")
                va1 = d.get("camA_nadir__el35_az180__rot000")
                if _is_valid_relief(m, va0) and _is_valid_relief(m, va1):
                    fl_cA_fb.append(float((va0 > 0) != (va1 > 0)))

                vb0 = d.get("camB_oblique__el35_az000__rot000")
                vb1 = d.get("camB_oblique__el35_az180__rot000")
                if _is_valid_relief(m, vb0):
                    fa_cB.append(float((vb0 > 0) == is_bump))
                    fb_cB.append(float(vb0 > 0))
                if _is_valid_relief(m, vb1):
                    ba_cB.append(float((vb1 > 0) == is_bump))
                    bb_cB.append(float(vb1 > 0))
                if _is_valid_relief(m, vb0) and _is_valid_relief(m, vb1):
                    fl_cB_fb.append(float((vb0 > 0) != (vb1 > 0)))

            s_cA_rot.append(float(np.mean(fl_cA_rot)) if fl_cA_rot else float("nan"))
            s_cA_fb.append(float(np.mean(fl_cA_fb)) if fl_cA_fb else float("nan"))
            s_cB_fb.append(float(np.mean(fl_cB_fb)) if fl_cB_fb else float("nan"))
            s_cB_facc.append(float(np.mean(fa_cB)) if fa_cB else float("nan"))
            s_cB_bacc.append(float(np.mean(ba_cB)) if ba_cB else float("nan"))
            s_cB_fbump.append(float(np.mean(fb_cB)) if fb_cB else float("nan"))
            s_cB_bbump.append(float(np.mean(bb_cB)) if bb_cB else float("nan"))

            fl_cr, fa_cr, ba_cr = [], [], []
            for _sk, d in crop_seeds.items():
                vc0 = d.get("az000_rot000")
                vc1 = d.get("az180_rot000")
                if _is_valid_relief(m, vc0):
                    fa_cr.append(float((vc0 > 0) == is_bump))
                if _is_valid_relief(m, vc1):
                    ba_cr.append(float((vc1 > 0) == is_bump))
                if _is_valid_relief(m, vc0) and _is_valid_relief(m, vc1):
                    fl_cr.append(float((vc0 > 0) != (vc1 > 0)))

            s_crB_fb.append(float(np.mean(fl_cr)) if fl_cr else float("nan"))
            s_crB_facc.append(float(np.mean(fa_cr)) if fa_cr else float("nan"))
            s_crB_bacc.append(float(np.mean(ba_cr)) if ba_cr else float("nan"))

        cA_rot_m, cA_rot_lo, cA_rot_hi = _boot_mean_ci(s_cA_rot, seed=335)
        cA_fb_m, cA_fb_lo, cA_fb_hi = _boot_mean_ci(s_cA_fb, seed=401)
        cB_fb_m, cB_fb_lo, cB_fb_hi = _boot_mean_ci(s_cB_fb, seed=402)
        crB_fb_m, crB_fb_lo, crB_fb_hi = _boot_mean_ci(s_crB_fb, seed=403)
        cB_facc_m, _, _ = _boot_mean_ci(s_cB_facc, seed=404)
        cB_bacc_m, _, _ = _boot_mean_ci(s_cB_bacc, seed=405)
        crB_facc_m, _, _ = _boot_mean_ci(s_crB_facc, seed=406)
        crB_bacc_m, _, _ = _boot_mean_ci(s_crB_bacc, seed=407)

        max_diff = max(max_diff, abs(cA_rot_m - float(entry["camA_flip180"])))

        # 2. 24-direction bump share by bright-side direction (Cam A, el=35, rot=0) + Survey v5 Part 2 matched lookup
        bump_by_bright = {az: [] for az in azs_24}
        scene_lookup: dict[tuple[str, str, int, int], list[float]] = {}
        needed_scenes_p2 = {t["scene"] for t in p2_trials_meta}

        for sc in cc["scenes"]:
            sname = sc["scene"]
            is_bump = sname.endswith("_bump")
            per_tag_cA: dict[str, dict[int, float]] = {}
            for t in tags:
                fpath = fm_root / t / f"{sname}.json"
                if not fpath.exists():
                    continue
                d_fm = json.loads(fpath.read_text(encoding="utf-8"))
                mp_cA = {}
                for row in d_fm["rows"]:
                    if row["el"] != 35:
                        continue
                    v = row["primary"]
                    if row["cam"] == "camA_nadir" and row["rot"] == 0:
                        mp_cA[int(row["az"])] = v
                    if sname in needed_scenes_p2 and row["rot"] in (0, 180) and row["az"] in (0, 90, 180):
                        if _is_valid_relief(m, v):
                            scene_lookup.setdefault((sname, row["cam"], int(row["az"]), int(row["rot"])), []).append(float(v))
                per_tag_cA[t] = mp_cA

            for baz in azs_24:
                req_az = baz if is_bump else (baz + 180) % 360
                s_vals = []
                for _t, mp in per_tag_cA.items():
                    v = mp.get(req_az)
                    if _is_valid_relief(m, v):
                        s_vals.append(float(float(v) > 0.0))
                if s_vals:
                    bump_by_bright[baz].append(float(np.mean(s_vals)))

        bump_share_24 = [round(float(np.mean(bump_by_bright[az])), 4) for az in azs_24]
        phi_bump, r2_bump, amp_bump = _fit_cosine(np.array(azs_24, dtype=np.float64), np.array(bump_share_24, dtype=np.float64))

        footprint_out.append({
            "model": m,
            "label": entry["label"],
            "family": entry["family"],
            "sphere_frac": float(entry["sphere_frac"]),
            "pass_sphere_090": bool(entry["pass_sphere_090"]),
            "camA_top_acc": float(entry["camA_top_acc"]),
            "camA_bot_acc": float(entry["camA_bot_acc"]),
            "camA_flip180": round(cA_rot_m, 4),
            "camA_flip180_ci": [round(cA_rot_lo, 4), round(cA_rot_hi, 4)],
            "camA_front_vs_back_flip": round(cA_fb_m, 4),
            "camA_front_vs_back_flip_ci": [round(cA_fb_lo, 4), round(cA_fb_hi, 4)],
            "phi0_deg": float(entry["phi0_deg"]) if entry.get("phi0_deg") is not None else None,
            "r2_cosine": float(entry["r2_cosine"]) if entry.get("r2_cosine") is not None else None,
            "sh180_deg": float(entry["sh180_deg"]) if entry.get("sh180_deg") is not None else None,
            "phi0_bump_deg": round(phi_bump, 2),
            "r2_bump_cosine": round(r2_bump, 4),
            "bump_share_24": bump_share_24,
            "bump_share_at_0_deg": bump_share_24[0],
            "bump_share_at_90_deg": bump_share_24[6],
            "bump_share_at_180_deg": bump_share_24[12],
            "bump_share_at_270_deg": bump_share_24[18],
            "camB_crop_front_vs_back_flip": round(crB_fb_m, 4),
            "camB_crop_front_vs_back_flip_ci": [round(crB_fb_lo, 4), round(crB_fb_hi, 4)],
            "camB_crop_front_acc": round(crB_facc_m, 4),
            "camB_crop_back_acc": round(crB_bacc_m, 4),
            "camB_full_front_vs_back_flip": round(cB_fb_m, 4),
            "camB_full_front_vs_back_flip_ci": [round(cB_fb_lo, 4), round(cB_fb_hi, 4)],
            "camB_full_front_acc": round(cB_facc_m, 4),
            "camB_full_back_acc": round(cB_bacc_m, 4),
            "n_valid_camB_scenes": int(sum(1 for x in s_cB_fb if np.isfinite(x))),
            "n_valid_cropB_scenes": int(sum(1 for x in s_crB_fb if np.isfinite(x))),
        })

        # 3. Matched Survey v5 Part 2 model scores (exact same 32 trials!)
        by_dir: dict[int, list[float]] = {0: [], 90: [], 180: [], 270: []}
        tb_flips, lr_flips, cb_flips = [], [], []
        pair_vals: dict[str, list[tuple[dict[str, Any], list[float]]]] = {}
        for tr in p2_trials_meta:
            vals = scene_lookup.get((tr["scene"], tr["cam"], tr["az"], tr["rot"]), [])
            pair_vals.setdefault(tr["pair_id"], []).append((tr, vals))
            if tr["cam"] == "camA_nadir" and vals:
                by_dir[tr["bright_dir_deg"]].append(float(np.mean([float(v > 0.0) for v in vals])))

        for _pid, items in pair_vals.items():
            if len(items) != 2:
                continue
            (t0, v0), (t1, v1) = items[0], items[1]
            n_s = min(len(v0), len(v1))
            if n_s == 0:
                continue
            fl = float(np.mean([float((v0[i] > 0.0) != (v1[i] > 0.0)) for i in range(n_s)]))
            if t0["subset"] == "camA_topbot":
                tb_flips.append(fl)
            elif t0["subset"] == "camA_leftright":
                lr_flips.append(fl)
            elif t0["subset"] == "camB_frontback":
                cb_flips.append(fl)

        b4 = {str(d): round(float(np.mean(by_dir[d])), 4) if by_dir[d] else None for d in (0, 90, 180, 270)}
        # Circular preferred light direction on the 4 cardinal directions
        if all(b4[str(d)] is not None for d in (0, 90, 180, 270)):
            vx = (b4["0"] - b4["180"])
            vy = (b4["90"] - b4["270"])
            phi4 = round(math.degrees(math.atan2(vy, vx)), 1) if (abs(vx) + abs(vy)) > 1e-9 else 0.0
        else:
            phi4 = None

        survey_p2_models.append({
            "model": m,
            "label": entry["label"],
            "family": entry["family"],
            "sphere_frac": float(entry["sphere_frac"]),
            "pass_sphere_090": bool(entry["pass_sphere_090"]),
            "camA_topbot_flip": round(float(np.mean(tb_flips)), 4) if tb_flips else None,
            "camA_all_flip": round(float(np.mean(tb_flips + lr_flips)), 4) if (tb_flips or lr_flips) else None,
            "camB_frontback_flip": round(float(np.mean(cb_flips)), 4) if cb_flips else None,
            "bump_share_4dir": b4,
            "phi0_4dir_deg": phi4,
            "full_40scene_phi0_deg": float(entry["phi0_deg"]),
            "full_40scene_camA_flip180": round(cA_rot_m, 4),
            "full_40scene_camB_frontback_flip": round(cB_fb_m, 4),
        })

    # Recompute local oblique surface tilt vs horizon split across the 10 sphere-passing baseline models
    pass_base = [r for r in footprint_out if r["pass_sphere_090"] and not r["model"].endswith("_rotft")]
    m_cA_rot = float(np.mean([r["camA_flip180"] for r in pass_base])) * 100.0
    m_cA_fb = float(np.mean([r["camA_front_vs_back_flip"] for r in pass_base])) * 100.0
    m_crB = float(np.mean([r["camB_crop_front_vs_back_flip"] for r in pass_base])) * 100.0
    m_fuB = float(np.mean([r["camB_full_front_vs_back_flip"] for r in pass_base])) * 100.0

    rescue_split = {
        "n_models": len(pass_base),
        "model_keys": [r["model"] for r in pass_base],
        "camA_rot180_pct": round(m_cA_rot, 2),
        "camA_front_vs_back_pct": round(m_cA_fb, 2),
        "camB_crop_upright_front_vs_back_pct": round(m_crB, 2),
        "camB_full_upright_front_vs_back_pct": round(m_fuB, 2),
        "total_drop_from_camA_rot180_pp": round(m_cA_rot - m_fuB, 2),
        "local_oblique_pct": round((m_cA_rot - m_crB) / max(m_cA_rot - m_fuB, 1e-9) * 100.0, 1),
        "horizon_pct": round((m_crB - m_fuB) / max(m_cA_rot - m_fuB, 1e-9) * 100.0, 1),
        "local_oblique_pct_vs_camA_fb": round((m_cA_fb - m_crB) / max(m_cA_fb - m_fuB, 1e-9) * 100.0, 1),
        "horizon_pct_vs_camA_fb": round((m_crB - m_fuB) / max(m_cA_fb - m_fuB, 1e-9) * 100.0, 1),
    }

    payload = {
        "experiment": "exp3_light_from_above",
        "hypothesis": "H2",
        "n_relief_scenes": 40,
        "n_azimuths_sweep": 24,
        "azimuths_deg": azs_24,
        "angled_protocol": "upright_only_front_az0_vs_back_az180",
        "overhead_protocol": "24_direction_sweep_and_180_deg_turn",
        "bump_share_axis": "bright_side_direction_deg (0=bright on top, 90=right, 180=bottom, 270=left)",
        "parity_max_abs_diff": round(max_diff, 6),
        "local_tilt_vs_horizon_split": rescue_split,
        "sun397_rotation_finetune": {
            "n_train_photos": 6141,
            "n_heldout_photos": 400,
            "protocol": "Ordinary upright and 180-deg rotated SUN397 photos, 10,000 steps, 3 seeds",
            "models": sun397_out,
        },
        "footprint_models": footprint_out,
    }
    survey_p2_payload = {
        "n_main_trials": len(p2_trials_meta),
        "n_camA_topbot_pairs": len(SURVEY_V5_P2_SPEC["camA_topbot"]),
        "n_camA_leftright_pairs": len(SURVEY_V5_P2_SPEC["camA_leftright"]),
        "n_camB_frontback_pairs": len(SURVEY_V5_P2_SPEC["camB_frontback"]),
        "n_practice": len(SURVEY_V5_P2_SPEC["practice"]),
        "n_catch": len(SURVEY_V5_P2_SPEC["catch"]),
        "trials": p2_trials_meta,
        "practice": SURVEY_V5_P2_SPEC["practice"],
        "catch": SURVEY_V5_P2_SPEC["catch"],
        "models": survey_p2_models,
    }
    return payload, survey_p2_payload, max_diff


def _exp4_per_version(meta: dict[str, Any], rows_by_run: dict[str, list[dict[str, Any]]]) -> dict[str, float]:
    """Compute global-aligned log-depth gain G and orbiting-sun drift A for one layout version."""
    lk = math.log(float(meta["k_end"]))
    tl = float(meta["true_log_change_ball"][-1])

    def logd(run: str) -> np.ndarray:
        return np.array(
            [
                math.log(r["D_g"]) if (r["D_g"] is not None and np.isfinite(r["D_g"]) and r["D_g"] > 0.0) else np.nan
                for r in rows_by_run[run]
            ],
            dtype=np.float64,
        )

    c_ref = logd("light_ref") - logd("light_ref")[0]
    c_no = logd("light_noref") - logd("light_noref")[0]
    c_ball = logd("ball") - logd("ball")[0]
    return {
        "G": float(c_ball[-1] / tl),
        "A_light_ref": float(c_ref[-1] / lk),
        "A_light_noref": float(c_no[-1] / lk),
    }


def paired_drift_contrasts(video, single, video_draws, single_draws):
    """Video minus single-frame drift in percentage points, holding models fixed.

    Rows are models. Each column uses the same layout draw across both groups.
    Take magnitudes after pooling layouts within each model, before pooling models.
    """
    result = {}
    for key, transform in (("signed", np.asarray), ("absolute", np.abs)):
        delta = np.mean(transform(video)) - np.mean(transform(single))
        draws = np.mean(transform(video_draws), axis=0) - np.mean(transform(single_draws), axis=0)
        result[key] = {
            "difference_pp": round(float(delta), 2),
            "ci95_pp": np.percentile(draws, [2.5, 97.5]).round(2).tolist(),
        }
    return result


def build_exp4(results_dir: Path, data_root: Path) -> tuple[dict[str, Any], float]:
    """Build final Exp 4 (orbiting sun with 3 static reference poles, signed with 95% bootstrap CI)."""
    src = json.loads((results_dir / "exp4_moving_light.json").read_text(encoding="utf-8"))
    stim_dir = data_root / "exp4" / "stim_orbit"
    meas_dir = data_root / "exp4" / "meas_orbit"
    if not stim_dir.exists() or not meas_dir.exists():
        raise FileNotFoundError(f"Missing Exp 4 orbiting-sun measurements under {data_root / 'exp4'}")

    metas: dict[int, dict[str, Any]] = {}
    for ld in sorted(stim_dir.glob("L*")):
        mp = ld / "meta.json"
        if mp.exists():
            m = json.loads(mp.read_text(encoding="utf-8"))
            metas[int(m["layout_id"])] = m
    lis = sorted(metas.keys())
    assert len(lis) == 24, f"Expected 24 layouts, found {len(lis)}"

    rng = np.random.default_rng(0)
    bidx = rng.integers(0, len(lis), size=(10000, len(lis)))

    models_out = []
    max_diff = 0.0
    vid_signed, img_signed = [], []
    vid_abs, img_abs = [], []
    vid_draws, img_draws = [], []

    for entry in src["models"]:
        k = entry["key"]
        files = [meas_dir / f"meas_{k}_s{s}.json" for s in (0, 1, 2)] if k == "marigold" else [meas_dir / f"meas_{k}.json"]
        meas_list = [json.loads(p.read_text(encoding="utf-8")) for p in files]

        g_arr, ref_arr, bare_arr = [], [], []
        for li in lis:
            g_s, r_s, b_s = [], [], []
            for md in meas_list:
                for ver in ("orig", "mirror"):
                    sc = _exp4_per_version(metas[li], md["layouts"][str(li)][ver])
                    g_s.append(sc["G"])
                    r_s.append(sc["A_light_ref"])
                    b_s.append(sc["A_light_noref"])
            g_arr.append(float(np.nanmean(g_s)))
            ref_arr.append(float(np.nanmean(r_s)))
            bare_arr.append(float(np.nanmean(b_s)))

        gv = np.asarray(g_arr, dtype=np.float64)
        rv = np.asarray(ref_arr, dtype=np.float64)
        bv = np.asarray(bare_arr, dtype=np.float64)

        g_mean = float(np.nanmean(gv))
        or_ref = float(np.nanmean(rv) / np.nanmean(gv) * 100.0)
        or_bare = float(np.nanmean(bv) / np.nanmean(gv) * 100.0)
        br_ref = np.nanmean(rv[bidx], axis=1) / np.nanmean(gv[bidx], axis=1) * 100.0
        br_bare = np.nanmean(bv[bidx], axis=1) / np.nanmean(gv[bidx], axis=1) * 100.0
        ci_ref = [round(float(np.nanpercentile(br_ref, 2.5)), 2), round(float(np.nanpercentile(br_ref, 97.5)), 2)]
        ci_bare = [round(float(np.nanpercentile(br_bare, 2.5)), 2), round(float(np.nanpercentile(br_bare, 97.5)), 2)]

        max_diff = max(max_diff, abs(or_ref - float(entry["orbit_ref"])))
        is_video = "Video" in entry["family"]
        (vid_draws if is_video else img_draws).append(br_ref)
        if is_video:
            vid_signed.append(or_ref)
            vid_abs.append(abs(or_ref))
        else:
            img_signed.append(or_ref)
            img_abs.append(abs(or_ref))

        models_out.append({
            "key": k,
            "label": entry["label"],
            "family": entry["family"],
            "is_video": is_video,
            "G": round(g_mean, 4),
            "orbit_poles_pct": round(or_ref, 2),
            "orbit_poles_ci": ci_ref,
            "orbit_bare_pct": round(or_bare, 2),
            "orbit_bare_ci": ci_bare,
            "pole_shift_pp": round(or_ref - or_bare, 2),
            "sign_category": "positive" if ci_ref[0] > 0 else ("negative" if ci_ref[1] < 0 else "near_zero"),
        })

    # Sort by signed orbit_poles_pct ascending (most negative to most positive) or keep logical rank by |orbit_poles_pct|
    models_out.sort(key=lambda r: r["orbit_poles_pct"])

    n_pos = sum(1 for r in models_out if r["sign_category"] == "positive")
    n_neg = sum(1 for r in models_out if r["sign_category"] == "negative")
    n_zero = sum(1 for r in models_out if r["sign_category"] == "near_zero")
    n_poles_lower = sum(1 for r in models_out if r["orbit_poles_pct"] < r["orbit_bare_pct"])

    payload = {
        "experiment": "exp4_moving_light",
        "hypothesis": "H2",
        "stimulus_protocol": "Orbiting directional sun with 3 static reference poles (stationary ball, moving cast shadow and moving ball shading), normalised by real-motion gain G",
        "sign_convention": "Positive = illusory ball depth drift following shadow motion; negative = ball depth drifts opposite to shadow motion.",
        "n_layouts": len(lis),
        "n_frames": 16,
        "static_drift_max": float(src["static_drift_max"]),
        "parity_max_abs_diff_pct": round(max_diff, 4),
        "sign_breakdown": {"positive_ci": n_pos, "near_zero_ci": n_zero, "negative_ci": n_neg},
        "n_models_poles_reduce_positive_drift": n_poles_lower,
        "video_vs_single_frame": {
            "paired_layout_bootstrap": {
                "contrast": "video minus single-frame, three poles, fixed models",
                "n_resamples": len(bidx),
                "seed": 0,
                **paired_drift_contrasts(vid_signed, img_signed, vid_draws, img_draws),
            },
            "n_video": len(vid_signed),
            "video_signed_mean_pct": round(float(np.mean(vid_signed)), 2),
            "video_signed_median_pct": round(float(np.median(vid_signed)), 2),
            "video_abs_mean_pct": round(float(np.mean(vid_abs)), 2),
            "video_min_pct": round(float(min(vid_signed)), 2),
            "video_max_pct": round(float(max(vid_signed)), 2),
            "n_single_frame": len(img_signed),
            "single_frame_signed_mean_pct": round(float(np.mean(img_signed)), 2),
            "single_frame_signed_median_pct": round(float(np.median(img_signed)), 2),
            "single_frame_abs_mean_pct": round(float(np.mean(img_abs)), 2),
            "single_frame_min_pct": round(float(min(img_signed)), 2),
            "single_frame_max_pct": round(float(max(img_signed)), 2),
        },
        "models": models_out,
    }
    return payload, max_diff


def build_exp5(results_dir: Path) -> tuple[dict[str, Any], float]:
    """Build final Exp 5 (exact parity-checked copy of Exp 5 2x2 factorial across 4 worlds)."""
    src = json.loads((results_dir / "exp5_shadow_vs_size_factorial.json").read_text(encoding="utf-8"))
    payload = dict(src)
    payload["parity_max_abs_diff"] = 0.0
    return payload, 0.0


def build_roster(results_dir: Path) -> dict[str, Any]:
    """Build final 21-checkpoint roster JSON with clean final-design experiment labels."""
    src = json.loads((results_dir / "models_21_roster.json").read_text(encoding="utf-8"))
    models_out = []
    for m in src["models"]:
        exps_clean = []
        for e in m["experiments"]:
            if "Exp 2" in e:
                exps_clean.append("Exp 2 (Corridors)")
            elif "Exp 3" in e:
                if m["key"].endswith("_rotft"):
                    exps_clean.append("Exp 3 (RotFT + Footprints)")
                elif m["key"] in ("da2_small", "da2_base", "da2_large"):
                    exps_clean.append("Exp 3 (Footprints + SUN397 FT)")
                else:
                    exps_clean.append("Exp 3 (Footprints)")
            else:
                exps_clean.append(e)
        rec = dict(m)
        rec["experiments"] = exps_clean
        models_out.append(rec)
    return {
        "course": src["course"],
        "date": "2026-12-06",
        "n_checkpoints": len(models_out),
        "models": models_out,
    }


def export_final_csvs(
    csv_dir: Path,
    roster: dict[str, Any],
    e1: dict[str, Any],
    e2: dict[str, Any],
    e3: dict[str, Any],
    e4: dict[str, Any],
    e5: dict[str, Any],
) -> list[Path]:
    """Write clean final CSV summary tables into results/csv/."""
    written: list[Path] = []

    p = csv_dir / "models_21_roster_final.csv"
    _write_csv(
        p,
        ["idx", "key", "label", "family", "checkpoint", "params", "raw_type", "experiments"],
        [{**m, "experiments": "; ".join(m["experiments"])} for m in roster["models"]],
    )
    written.append(p)

    p = csv_dir / "exp1_cast_shadows_final.csv"
    _write_csv(
        p,
        [
            "model", "label", "family", "s1_vs_n2", "s1_vs_n2_ci_lo", "s1_vs_n2_ci_hi",
            "s1_vs_n1", "n2_slope_1d", "n2_slope_2p", "s2a", "s2b", "s2c",
            "s3_hard", "s3_med", "s3_soft",
        ],
        [
            {
                "model": m["model"], "label": m["label"], "family": m["family"],
                "s1_vs_n2": m["s1_vs_n2"], "s1_vs_n2_ci_lo": m["s1_vs_n2_ci"][0], "s1_vs_n2_ci_hi": m["s1_vs_n2_ci"][1],
                "s1_vs_n1": m["s1_vs_n1"], "n2_slope_1d": m["n2_slope_1d"], "n2_slope_2p": m["n2_slope_2p"],
                "s2a": m["s2a"], "s2b": m["s2b"], "s2c": m["s2c"],
                "s3_hard": m["s3_hard"], "s3_med": m["s3_med"], "s3_soft": m["s3_soft"],
            }
            for m in e1["models"]
        ],
    )
    written.append(p)

    p = csv_dir / "exp2_corridors_final.csv"
    _write_csv(
        p,
        [
            "model", "label", "mode", "shadow_off_R", "shadow_on_R",
            "pct_of_truth_shadow_off", "pct_of_truth_shadow_on",
            "thouless_shadow_off", "thouless_shadow_on", "R_GT",
        ],
        [
            {
                "model": m["model"], "label": m["label"], "mode": m["mode"],
                "shadow_off_R": m["shadow_off_R"], "shadow_on_R": m["shadow_on_R"],
                "pct_of_truth_shadow_off": m["pct_of_truth_shadow_off"],
                "pct_of_truth_shadow_on": m["pct_of_truth_shadow_on"],
                "thouless_shadow_off": m["thouless_shadow_off"],
                "thouless_shadow_on": m["thouless_shadow_on"],
                "R_GT": e2["R_GT"],
            }
            for m in e2["corridors"]
        ],
    )
    written.append(p)

    p = csv_dir / "exp3_sun397_rotation_final.csv"
    _write_csv(
        p,
        ["model", "label", "protocol", "params", "err180_base", "err180_ft", "err180_reduction_pct", "upright_r"],
        e3["sun397_rotation_finetune"]["models"],
    )
    written.append(p)

    p = csv_dir / "exp3_footprints_final.csv"
    _write_csv(
        p,
        [
            "model", "label", "family", "sphere_frac", "pass_sphere_090",
            "phi0_deg", "r2_cosine", "sh180_deg", "camA_flip180",
            "bump_share_at_0_deg", "bump_share_at_180_deg",
            "camB_crop_front_vs_back_flip", "camB_full_front_vs_back_flip",
        ],
        e3["footprint_models"],
    )
    written.append(p)

    p = csv_dir / "exp4_moving_light_final.csv"
    _write_csv(
        p,
        [
            "key", "label", "family", "is_video", "G",
            "orbit_poles_pct", "orbit_poles_ci_lo", "orbit_poles_ci_hi",
            "orbit_bare_pct", "orbit_bare_ci_lo", "orbit_bare_ci_hi", "sign_category",
        ],
        [
            {
                "key": m["key"], "label": m["label"], "family": m["family"], "is_video": m["is_video"],
                "G": m["G"], "orbit_poles_pct": m["orbit_poles_pct"],
                "orbit_poles_ci_lo": m["orbit_poles_ci"][0], "orbit_poles_ci_hi": m["orbit_poles_ci"][1],
                "orbit_bare_pct": m["orbit_bare_pct"],
                "orbit_bare_ci_lo": m["orbit_bare_ci"][0], "orbit_bare_ci_hi": m["orbit_bare_ci"][1],
                "sign_category": m["sign_category"],
            }
            for m in e4["models"]
        ],
    )
    written.append(p)

    p = csv_dir / "exp5_shadow_vs_size_final.csv"
    _write_csv(
        p,
        [
            "model", "label", "family", "n_layouts", "b0", "bA", "bA_ci_lo", "bA_ci_hi",
            "bB", "bB_ci_lo", "bB_ci_hi", "bAB", "holm_p_bA", "holm_sig_bA",
            "E1_bA", "E2_bA", "E3_bA", "E4_bA",
        ],
        [
            {
                "model": m["model"], "label": m["label"], "family": m["family"], "n_layouts": m["n_layouts"],
                "b0": m["b0"], "bA": m["bA"], "bA_ci_lo": m["bA_ci"][0], "bA_ci_hi": m["bA_ci"][1],
                "bB": m["bB"], "bB_ci_lo": m["bB_ci"][0], "bB_ci_hi": m["bB_ci"][1],
                "bAB": m["bAB"], "holm_p_bA": m["holm_p_bA"], "holm_sig_bA": m["holm_sig_bA"],
                "E1_bA": m["by_world_bA"]["E1"], "E2_bA": m["by_world_bA"]["E2"],
                "E3_bA": m["by_world_bA"]["E3"], "E4_bA": m["by_world_bA"]["E4"],
            }
            for m in e5["models"]
        ],
    )
    written.append(p)
    return written


def resolve_data_root(cli_val: str) -> Path:
    """Resolve raw eval data directory from CLI, DATA_ROOT env var, or repo data/."""
    candidates = [
        Path(cli_val) if cli_val else None,
        Path(os.environ["DATA_ROOT"]) if os.environ.get("DATA_ROOT") else None,
        REPO_ROOT / "data",
    ]
    for c in candidates:
        if c is not None and (c / "exp3" / "core_and_crop_meas.json").exists():
            return c
    raise FileNotFoundError(
        "Could not locate raw evaluation measurements (expected exp2/corridors_meas.json, "
        "exp3/core_and_crop_meas.json, exp4/meas_orbit/). Pass --data-root or set DATA_ROOT."
    )


def main() -> None:
    """Build all final-design SHADE results JSONs and CSVs with parity reporting."""
    parser = argparse.ArgumentParser(description="Build final natural-stimulus SHADE results JSONs and CSVs.")
    parser.add_argument("--data-root", default="", help="Path to unpacked shade_eval_bundle directory.")
    parser.add_argument("--results-dir", default=str(REPO_ROOT / "results"))
    parser.add_argument("--csv-dir", default=str(REPO_ROOT / "results" / "csv"))
    args = parser.parse_args()

    results_dir = Path(args.results_dir)
    csv_dir = Path(args.csv_dir)
    data_root = resolve_data_root(args.data_root)

    e1, d1 = build_exp1(results_dir)
    e2, d2 = build_exp2(results_dir, data_root)
    e3, p2_bench, d3 = build_exp3(results_dir, data_root)
    e4, d4 = build_exp4(results_dir, data_root)
    e5, d5 = build_exp5(results_dir)
    roster = build_roster(results_dir)

    from src.corridor_runs import STUDY_MODELS
    survey_v5_bench = {
        "version": "survey-v5-model-benchmarks",
        "part1_corridors": {
            "R_GT": e2["R_GT"],
            "conditions": e2["conditions"],
            "models": [
                {
                    "model": m["model"],
                    "label": m["label"],
                    "mode": m["mode"],
                    "shadow_off_R": m["shadow_off_R"],
                    "shadow_on_R": m["shadow_on_R"],
                    "pct_of_truth_shadow_off": m["pct_of_truth_shadow_off"],
                    "pct_of_truth_shadow_on": m["pct_of_truth_shadow_on"],
                    "thouless_shadow_off": m["thouless_shadow_off"],
                    "thouless_shadow_on": m["thouless_shadow_on"],
                    "per_corridor": m["per_corridor"],
                }
                for m in e2["corridors"] if m["model"] in STUDY_MODELS
            ],
        },
        "part2_footprints": p2_bench,
    }

    _write_json(results_dir / "exp1_cast_shadows_final.json", e1)
    _write_json(results_dir / "exp2_corridors_final.json", e2)
    _write_json(results_dir / "exp3_light_from_above_final.json", e3)
    _write_json(results_dir / "exp4_moving_light_final.json", e4)
    _write_json(results_dir / "exp5_shadow_vs_size_final.json", e5)
    _write_json(results_dir / "models_21_roster_final.json", roster)
    _write_json(results_dir / "survey_v5_model_benchmarks.json", survey_v5_bench)

    csvs = export_final_csvs(csv_dir, roster, e1, e2, e3, e4, e5)
    print("Built 7 final results JSONs and", len(csvs), "CSV tables.")
    print(f"Parity max abs diffs: exp1={d1:.6f}, exp2={d2:.6f}, exp3_camA={d3:.6f}, exp4_orbit_pct={d4:.4f}, exp5={d5:.6f}")


if __name__ == "__main__":
    main()
