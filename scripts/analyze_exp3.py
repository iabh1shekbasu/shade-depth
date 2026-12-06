#!/usr/bin/env python3
"""Analyze Experiment 3 predictions (footprints/craters, upright cropped Cam B, cosine tuning, sphere check).

Outputs JSON matching the exact schema of ``results/exp3_light_from_above_final.json``.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
from scipy import ndimage

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.measure.exp3_metrics import (
    NORMAL_XY_SIGNS,
    compute_flip180_rate,
    compute_shift180_deg,
    fit_cosine_tuning,
    measure_depth_relief,
    measure_normal_relief,
    rot_cw_np,
    to_aligned_relief_depth,
)
from src.models.registry import MODEL_SPECS


def _score_one_frame(
    raw: np.ndarray,
    model_key: str,
    gt_z0: np.ndarray,
    shape0: np.ndarray,
    ring0: np.ndarray,
    rot_deg: int,
) -> float:
    """Score one depth or surface-normal relief prediction (+ = bump, - = dent, NaN = invalid)."""
    spec = MODEL_SPECS[model_key]
    sm = rot_cw_np(shape0 > 0, rot_deg)
    rm = rot_cw_np(ring0 > 0, rot_deg)
    if spec.is_normal:
        return measure_normal_relief(raw, sm, xy_signs=NORMAL_XY_SIGNS.get(model_key, (1.0, 1.0)), rmask=rm)
    kind = "disp" if spec.raw_output_type == "disparity" else "depth"
    gt_z = rot_cw_np(gt_z0.astype(np.float64), rot_deg)
    bg = (~ndimage.binary_dilation(sm, iterations=4)) & np.isfinite(gt_z) & (gt_z > 0.05)
    z_al, _, near_m = to_aligned_relief_depth(raw, kind, spec.raw_output_type, gt_z, bg)
    val, _, _ = measure_depth_relief(z_al, near_m, sm, rm, kind=kind)
    return float(val)


def _compute_full_sweep_cosine(full_meas_dir: Path, tags: list[str], is_normal: bool) -> tuple[float | None, float | None, float | None]:
    """Compute 24-azimuth Cam A el=35 cosine tuning (phi0, R^2, shift180) from per-scene sweep JSONs."""
    # Match analyze_exp3b_full.py: average tag fits (or single tag) after per-scene z-scoring.
    phi0s, r2s, shs = [], [], []
    for tag in tags:
        tdir = full_meas_dir / tag
        if not tdir.is_dir():
            continue
        files = sorted(tdir.glob("S*.json"))
        if not files:
            continue
        az_by_rot: dict[int, list[np.ndarray]] = {0: [], 180: []}
        y_by_rot: dict[int, list[np.ndarray]] = {0: [], 180: []}
        for fp in files:
            obj = json.loads(fp.read_text(encoding="utf-8"))
            ts = float(obj["meta"]["sign"])
            for rot in (0, 180):
                rows = [
                    x for x in obj["rows"]
                    if x["cam"] == "camA_nadir" and x["el"] == 35 and x["rot"] == rot
                    and x["primary"] is not None
                    and (is_normal or abs(float(x["primary"])) <= 500.0)
                ]
                if len(rows) < 12:
                    continue
                az_img = np.array([x["eff_az"] for x in rows], dtype=np.float64)
                y_s = np.array([float(x["primary"]) * ts for x in rows], dtype=np.float64)
                sd = float(np.std(y_s))
                az_by_rot[rot].append(az_img)
                y_by_rot[rot].append((y_s - float(np.mean(y_s))) / max(sd, 1e-6))
        if not az_by_rot[0]:
            continue
        fit0 = fit_cosine_tuning(np.concatenate(az_by_rot[0]), np.concatenate(y_by_rot[0]), min_unique_angles=8)
        fit180 = (
            fit_cosine_tuning(np.concatenate(az_by_rot[180]), np.concatenate(y_by_rot[180]), min_unique_angles=8)
            if az_by_rot[180]
            else {"phi_deg": float("nan"), "r2": float("nan")}
        )
        if np.isfinite(fit0["phi_deg"]):
            phi0s.append(float(fit0["phi_deg"]))
        if np.isfinite(fit0["r2"]):
            r2s.append(float(fit0["r2"]))
        sh = compute_shift180_deg(fit0, fit180, min_r2=0.50)
        if sh is not None:
            shs.append(float(sh))
    phi_out = round(float(np.mean(phi0s)), 2) if phi0s else None
    r2_out = round(float(np.mean(r2s)), 4) if r2s else None
    sh_out = round(float(np.mean(shs)), 2) if shs else None
    return phi_out, r2_out, sh_out


def _analyze_archive_relief(
    stim_dir: Path,
    preds_dir: Path,
    sphere_dir: Path | None,
    crop_stim_dir: Path | None,
    crop_preds_dir: Path | None,
    full_meas_dir: Path | None,
    model_keys: list[str],
) -> dict[str, Any]:
    """Analyze full 40-scene Exp 3 relief predictions + optional cropped Cam B + 24-az sweep + sphere check."""
    scenes = sorted(d for d in stim_dir.iterdir() if d.is_dir() and (d / "gt_and_masks.npz").exists())
    fp_models: list[dict[str, Any]] = []

    for mkey in model_keys:
        spec = MODEL_SPECS[mkey]
        tags = [f"{mkey}_s{s}" for s in (0, 1, 2) if (preds_dir / f"{mkey}_s{s}").is_dir()]
        if not tags and (preds_dir / mkey).is_dir():
            tags = [mkey]
        if not tags:
            continue

        sph_frac = None
        sph_pass = None
        if sphere_dir and sphere_dir.is_dir():
            s_vals = []
            for tag in tags:
                sp = sphere_dir / f"{tag}.json"
                if sp.exists():
                    sobj = json.loads(sp.read_text(encoding="utf-8"))
                    s_vals.append(float(sobj.get("frac_convex", 0.0)))
            if s_vals:
                sph_frac = round(float(np.mean(s_vals)), 4)
                sph_pass = bool(sph_frac >= 0.90)

        cam_a_top, cam_a_bot, cam_a_fl, cam_b_fl = [], [], [], []
        cam_b_crop_fl = []
        az_all_0, y_all_0, az_all_180, y_all_180 = [], [], [], []

        for sdir in scenes:
            gt = np.load(sdir / "gt_and_masks.npz")
            is_bump = sdir.name.endswith("_bump")
            sign = 1.0 if is_bump else -1.0

            s_top, s_bot, s_fla, s_flb = [], [], [], []
            for tag in tags:
                zp_p = preds_dir / tag / f"{sdir.name}.npz"
                if not zp_p.exists():
                    continue
                zp = np.load(zp_p)
                for cam_name, fl_acc in (("camA_nadir", s_fla), ("camB_oblique", s_flb)):
                    gt_z0 = gt[f"{cam_name}_gt_z"]
                    sh0 = gt[f"{cam_name}_shape"]
                    rg0 = gt[f"{cam_name}_ring"]
                    vals: dict[tuple[int, int], float] = {}
                    for az in (0, 180):
                        for rot in (0, 180):
                            k = f"{cam_name}__el35_az{az:03d}__rot{rot:03d}"
                            if k in zp.files:
                                v = _score_one_frame(zp[k], mkey, gt_z0, sh0, rg0, rot)
                                vals[(az, rot)] = v
                                if cam_name == "camA_nadir" and np.isfinite(v):
                                    eff_az = (az + rot) % 360
                                    if rot == 0:
                                        az_all_0.append(float(eff_az))
                                        y_all_0.append(v * sign)
                                    else:
                                        az_all_180.append(float(eff_az))
                                        y_all_180.append(v * sign)
                    if cam_name == "camA_nadir":
                        t_seed, b_seed = [], []
                        for k_top in ((0, 0), (180, 180)):
                            v = vals.get(k_top, float("nan"))
                            if np.isfinite(v) and abs(v) > 1e-7:
                                t_seed.append(float((v > 0.0) == is_bump))
                        for k_bot in ((180, 0), (0, 180)):
                            v = vals.get(k_bot, float("nan"))
                            if np.isfinite(v) and abs(v) > 1e-7:
                                b_seed.append(float((v > 0.0) == is_bump))
                        if t_seed:
                            s_top.append(float(np.mean(t_seed)))
                        if b_seed:
                            s_bot.append(float(np.mean(b_seed)))
                        fl_seed = []
                        for az in (0, 180):
                            v0, v1 = vals.get((az, 0), float("nan")), vals.get((az, 180), float("nan"))
                            if np.isfinite(v0) and np.isfinite(v1) and abs(v0) > 1e-7 and abs(v1) > 1e-7:
                                fl_seed.append(float((v0 > 0.0) != (v1 > 0.0)))
                        if fl_seed:
                            fl_acc.append(float(np.mean(fl_seed)))
                    else:
                        # Angled view: upright only, front-lit (az=0) vs back-lit (az=180)
                        v0, v1 = vals.get((0, 0), float("nan")), vals.get((180, 0), float("nan"))
                        if np.isfinite(v0) and np.isfinite(v1) and abs(v0) > 1e-7 and abs(v1) > 1e-7:
                            fl_acc.append(float((v0 > 0.0) != (v1 > 0.0)))
            cam_a_top.append(float(np.mean(s_top)) if s_top else float("nan"))
            cam_a_bot.append(float(np.mean(s_bot)) if s_bot else float("nan"))
            cam_a_fl.append(float(np.mean(s_fla)) if s_fla else float("nan"))
            cam_b_fl.append(float(np.mean(s_flb)) if s_flb else float("nan"))

            if crop_stim_dir and crop_preds_dir and (crop_stim_dir / sdir.name / "gt_and_masks_crop.npz").exists():
                gtc = np.load(crop_stim_dir / sdir.name / "gt_and_masks_crop.npz")
                c_fl = []
                for tag in tags:
                    cp_p = crop_preds_dir / tag / f"{sdir.name}.npz"
                    if not cp_p.exists():
                        continue
                    zpc = np.load(cp_p)
                    # Upright cropped Cam B only: front-lit (az=0) vs back-lit (az=180)
                    k0, k1 = "az000_rot000", "az180_rot000"
                    if k0 in zpc.files and k1 in zpc.files:
                        v0 = _score_one_frame(zpc[k0], mkey, gtc["gt_z"], gtc["shape"], gtc["ring"], 0)
                        v1 = _score_one_frame(zpc[k1], mkey, gtc["gt_z"], gtc["shape"], gtc["ring"], 0)
                        if np.isfinite(v0) and np.isfinite(v1) and abs(v0) > 1e-7 and abs(v1) > 1e-7:
                            c_fl.append(float((v0 > 0.0) != (v1 > 0.0)))
                cam_b_crop_fl.append(float(np.mean(c_fl)) if c_fl else float("nan"))

        fl_a, fl_a_ci = compute_flip180_rate(cam_a_fl, seed=300)
        fl_b, fl_b_ci = compute_flip180_rate(cam_b_fl, seed=301)
        fl_c, fl_c_ci = compute_flip180_rate(cam_b_crop_fl, seed=42) if cam_b_crop_fl else (None, [None, None])
        if full_meas_dir and full_meas_dir.is_dir():
            phi0, r2c, sh180 = _compute_full_sweep_cosine(full_meas_dir, tags, spec.is_normal)
        else:
            fit0 = fit_cosine_tuning(np.array(az_all_0), np.array(y_all_0), min_unique_angles=8)
            fit180 = fit_cosine_tuning(np.array(az_all_180), np.array(y_all_180), min_unique_angles=8)
            phi0 = fit0["phi_deg"] if np.isfinite(fit0["phi_deg"]) else None
            r2c = fit0["r2"] if np.isfinite(fit0["r2"]) else None
            sh180 = compute_shift180_deg(fit0, fit180)
        top_acc = float(np.nanmean(cam_a_top)) if np.any(np.isfinite(cam_a_top)) else float("nan")
        bot_acc = float(np.nanmean(cam_a_bot)) if np.any(np.isfinite(cam_a_bot)) else float("nan")
        fp_models.append({
            "model": mkey,
            "label": spec.label,
            "family": spec.family,
            "sphere_frac": sph_frac,
            "pass_sphere_090": sph_pass,
            "camA_top_acc": round(top_acc, 4) if np.isfinite(top_acc) else None,
            "camA_bot_acc": round(bot_acc, 4) if np.isfinite(bot_acc) else None,
            "camA_flip180": fl_a,
            "camA_flip180_ci": fl_a_ci,
            "camB_crop_front_vs_back_flip": fl_c,
            "camB_crop_front_vs_back_flip_ci": fl_c_ci,
            "camB_full_front_vs_back_flip": fl_b,
            "camB_full_front_vs_back_flip_ci": fl_b_ci,
            "phi0_deg": phi0,
            "r2_cosine": r2c,
            "sh180_deg": sh180,
        })

    rescue_split: dict[str, float] = {}
    valid_crop = [
        m for m in fp_models
        if m["pass_sphere_090"] is True
        and not m["model"].endswith("_rotft")
        and m["camA_flip180"] is not None
        and m["camB_crop_front_vs_back_flip"] is not None
        and m["camB_full_front_vs_back_flip"] is not None
    ]
    if valid_crop:
        mean_a = 100.0 * float(np.mean([m["camA_flip180"] for m in valid_crop]))
        mean_c = 100.0 * float(np.mean([m["camB_crop_front_vs_back_flip"] for m in valid_crop]))
        mean_b = 100.0 * float(np.mean([m["camB_full_front_vs_back_flip"] for m in valid_crop]))
        tot_drop = mean_a - mean_b
        rescue_split = {
            "camA_rot180_pct": round(mean_a, 2),
            "camB_crop_upright_front_vs_back_pct": round(mean_c, 2),
            "camB_full_upright_front_vs_back_pct": round(mean_b, 2),
            "local_oblique_pct": round(100.0 * (mean_a - mean_c) / tot_drop, 1) if tot_drop > 0 else None,
            "horizon_pct": round(100.0 * (mean_c - mean_b) / tot_drop, 1) if tot_drop > 0 else None,
        }

    return {
        "experiment": "exp3_light_from_above",
        "hypothesis": "H2",
        "n_relief_scenes": len(scenes),
        "local_tilt_vs_horizon_split": rescue_split,
        "footprint_models": fp_models,
    }


def _analyze_clean_renders(stim_dir: Path, preds_dir: Path, sphere_dir: Path | None, model_keys: list[str]) -> dict[str, Any]:
    """Analyze clean repo Exp 3 renders produced by ``src/rendering/exp3_footprints.py`` + ``scripts/infer.py``."""
    metas = sorted(stim_dir.glob("*_meta.json"))
    records = [(mp.name[: -len("_meta.json")], json.loads(mp.read_text(encoding="utf-8"))) for mp in metas]
    scene_ids = sorted({f"{m['material']}_{m['shape']}_{m['polarity']}" for _, m in records})
    fp_models: list[dict[str, Any]] = []

    for mkey in model_keys:
        spec = MODEL_SPECS[mkey]
        tags = [f"{mkey}_s{s}" for s in (0, 1, 2) if (preds_dir / f"{mkey}_s{s}").is_dir()]
        if not tags and (preds_dir / mkey).is_dir():
            tags = [mkey]
        if not tags:
            continue
        sph_frac, sph_pass = None, None
        sdir_check = sphere_dir or (preds_dir / "sphere_validity")
        if sdir_check.is_dir():
            svals = []
            for tag in tags:
                if (sdir_check / f"{tag}.json").exists():
                    sobj = json.loads((sdir_check / f"{tag}.json").read_text(encoding="utf-8"))
                    svals.append(float(sobj.get("frac_convex", 0.0)))
            if svals:
                sph_frac = round(float(np.mean(svals)), 4)
                sph_pass = bool(sph_frac >= 0.90)

        fl_a_list, fl_b_list, fl_c_list = [], [], []
        top_accs = []
        for sid in scene_ids:
            for tag in tags:
                zp_p = preds_dir / tag / f"{sid}.npz"
                if not zp_p.exists():
                    continue
                zp = np.load(zp_p)
                for stem, meta in records:
                    if f"{meta['material']}_{meta['shape']}_{meta['polarity']}" != sid:
                        continue
                    gt = np.load(stim_dir / f"{stem}_gt_depth.npy")
                    masks = np.load(stim_dir / f"{stem}_masks.npz")
                    is_bump = meta["polarity"] == "bump"
                    k0, k1 = f"{stem}__rot000", f"{stem}__rot180"
                    if k0 in zp.files and k1 in zp.files:
                        v0 = _score_one_frame(zp[k0], mkey, gt, masks["inner"], masks["ring"], 0)
                        v1 = _score_one_frame(zp[k1], mkey, gt, masks["inner"], masks["ring"], 180)
                        if np.isfinite(v0) and np.isfinite(v1):
                            fl = float((v0 > 0.0) != (v1 > 0.0))
                            if meta["camera"] == "camA_nadir":
                                fl_a_list.append(fl)
                                top_accs.append(float((v0 > 0.0) == is_bump))
                            else:
                                fl_b_list.append(fl)
                    ck0, ck1 = f"{stem}_crop__rot000", f"{stem}_crop__rot180"
                    if ck0 in zp.files and ck1 in zp.files:
                        h_gt, w_gt = gt.shape
                        sx, sy = w_gt / 512.0, h_gt / 512.0
                        x0, y0, x1, y1 = int(round(128 * sx)), int(round(256 * sy)), int(round(384 * sx)), int(round(512 * sy))
                        v0c = _score_one_frame(zp[ck0], mkey, gt[y0:y1, x0:x1], masks["inner"][y0:y1, x0:x1], masks["ring"][y0:y1, x0:x1], 0)
                        v1c = _score_one_frame(zp[ck1], mkey, gt[y0:y1, x0:x1], masks["inner"][y0:y1, x0:x1], masks["ring"][y0:y1, x0:x1], 180)
                        if np.isfinite(v0c) and np.isfinite(v1c):
                            fl_c_list.append(float((v0c > 0.0) != (v1c > 0.0)))

        fla, flaci = compute_flip180_rate(fl_a_list, seed=300) if fl_a_list else (None, [None, None])
        flb, flbci = compute_flip180_rate(fl_b_list, seed=301) if fl_b_list else (None, [None, None])
        flc, flcci = compute_flip180_rate(fl_c_list, seed=302) if fl_c_list else (None, [None, None])
        fp_models.append({
            "model": mkey,
            "label": spec.label,
            "family": spec.family,
            "sphere_frac": sph_frac,
            "pass_sphere_090": sph_pass,
            "camA_top_acc": round(float(np.mean(top_accs)), 4) if top_accs else None,
            "camA_bot_acc": None,
            "camA_flip180": fla,
            "camA_flip180_ci": flaci,
            "camB_crop_flip180": flc,
            "camB_crop_flip180_ci": flcci,
            "camB_full_flip180": flb,
            "camB_full_flip180_ci": flbci,
            "phi0_deg": None,
            "r2_cosine": None,
            "sh180_deg": None,
        })

    return {
        "experiment": "exp3_rotation_and_footprints",
        "hypothesis": "H2",
        "n_sun397_test": 30,
        "n_relief_scenes": len(scene_ids),
        "cropped_rescue_split": {},
        "sun397_models": [],
        "footprint_models": fp_models,
    }


def main() -> None:
    """CLI entry point for Experiment 3 relief/footprint analysis."""
    parser = argparse.ArgumentParser(description="Analyze Experiment 3 relief predictions into canonical JSON.")
    parser.add_argument("--stim-dir", required=True, help="Experiment 3 relief stimulus directory.")
    parser.add_argument("--preds-dir", required=True, help="Predictions directory containing per-model .npz files.")
    parser.add_argument("--sphere-dir", default=None, help="Optional sphere_validity JSON directory.")
    parser.add_argument("--crop-stim-dir", default=None, help="Optional cropped Cam B stimulus directory.")
    parser.add_argument("--crop-preds-dir", default=None, help="Optional cropped Cam B predictions directory.")
    parser.add_argument("--full-meas-dir", default=None, help="Optional 24-azimuth full-sweep measurements directory.")
    parser.add_argument("--out", required=True, help="Output JSON path (same schema as results/exp3_rotation_and_footprints.json).")
    parser.add_argument("--models", default="all", help="'all' or comma-separated model keys.")
    args = parser.parse_args()

    stim_dir = Path(args.stim_dir)
    preds_dir = Path(args.preds_dir)
    keys = (
        [k for k, s in MODEL_SPECS.items() if "exp3" in s.experiments]
        if args.models == "all"
        else [m.strip() for m in args.models.split(",") if m.strip()]
    )
    is_archive = any(d.is_dir() and (d / "gt_and_masks.npz").exists() for d in stim_dir.iterdir())
    res = (
        _analyze_archive_relief(
            stim_dir,
            preds_dir,
            Path(args.sphere_dir) if args.sphere_dir else None,
            Path(args.crop_stim_dir) if args.crop_stim_dir else None,
            Path(args.crop_preds_dir) if args.crop_preds_dir else None,
            Path(args.full_meas_dir) if args.full_meas_dir else None,
            keys,
        )
        if is_archive
        else _analyze_clean_renders(stim_dir, preds_dir, Path(args.sphere_dir) if args.sphere_dir else None, keys)
    )
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(f"[EXP 3] Analyzed {len(res['footprint_models'])} model(s) across {res['n_relief_scenes']} relief scene(s) -> {out_path}")


if __name__ == "__main__":
    main()
