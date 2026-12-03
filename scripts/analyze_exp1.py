#!/usr/bin/env python3
"""Analyze Experiment 1 predictions to produce ``results/exp1_cast_shadow_lighting.json``.

Supports both:
  1. Clean repo renders (`src/rendering/exp1_rooms.py` + `scripts/infer.py`), and
  2. Full 12-room x 10-condition room subdirectories (`<room>/meta.json`, `masks.npz`, `<model>/<room>.npz`).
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

from src.measure.alignment import align_depth_map
from src.measure.exp1_metrics import ball_depth_readout, fit_2pred_shadow, fit_ws_slope
from src.models.registry import MODEL_SPECS
from src.stats.bootstrap import bootstrap_ci

_ALL_CONDS = ("S1", "N1", "N2", "S2a", "S2b", "S2c", "S3_hard", "S3_med", "S3_soft", "L")


def _r4(val: float) -> float | None:
    """Round finite float to 4 decimals or return None."""
    return round(float(val), 4) if np.isfinite(val) else None


def _analyze_room_grid_archive(stim_dir: Path, preds_dir: Path, model_keys: list[str]) -> dict[str, Any]:
    """Analyze full 12-room x 5x5 pose x 10-condition predictions (exact archive protocol)."""
    rooms = sorted(d for d in stim_dir.iterdir() if d.is_dir() and (d / "meta.json").exists() and (d / "masks.npz").exists())
    models_out: list[dict[str, Any]] = []
    seen_conds: set[str] = set()

    for mkey in model_keys:
        spec = MODEL_SPECS[mkey]
        tags = [f"{mkey}_s{s}" for s in (0, 1, 2) if (preds_dir / f"{mkey}_s{s}").is_dir()]
        if not tags and (preds_dir / mkey).is_dir():
            tags = [mkey]
        if not tags:
            continue

        sample_npz = np.load(preds_dir / tags[0] / f"{rooms[0].name}.npz")
        avail_conds = [c for c in _ALL_CONDS if f"{c}_e2_d2" in sample_npz.files]
        seen_conds.update(avail_conds)

        room_ws_n2: dict[str, list[float]] = {c: [] for c in avail_conds}
        room_ws_n1: dict[str, list[float]] = {c: [] for c in avail_conds}
        room_ws_raw_n2: list[float] = []
        room_s1_1d: list[float] = []
        room_n2_1d: list[float] = []
        room_n2_2p: list[float] = []

        for rdir in rooms:
            meta = json.loads((rdir / "meta.json").read_text(encoding="utf-8"))
            masks = np.load(rdir / "masks.npz")
            gt_z = masks["gt_z"].astype(np.float64)
            ball_masks = masks["ball"]
            w, h = int(meta["W"]), int(meta["H"])
            xb = int(round(meta["xb"]))

            sh_union = np.zeros((h, w), dtype=bool)
            for mk in masks.files:
                if mk.startswith(("S1_", "S2a_", "S2b_", "S2c_")):
                    sh_union |= masks[mk] > 0.5
            sh_excl = ndimage.binary_dilation(sh_union, iterations=4)
            sh_lookup = {(sc["cond"], sc["pose"]): sc["shadows"] for sc in meta["checks"]["shadow_checks"]}

            h_floor = np.zeros(5, dtype=np.float64)
            for i in range(5):
                ys_b = np.nonzero(ball_masks[i] > 0.5)[0]
                y_bot = int(ys_b.max()) if ys_b.size else int(round(meta["yb"][i])) + int(round(meta.get("R", 25)))
                strip = gt_z[min(y_bot + 1, h - 5) : min(y_bot + 5, h), max(xb - 6, 0) : min(xb + 7, w)]
                h_floor[i] = float(np.median(strip[np.isfinite(strip) & (strip > 0.1)]))

            s_s1 = np.full((5, 5), np.nan)
            for i in range(5):
                for j in range(5):
                    shs = sh_lookup.get(("S1", f"e{i}_d{j}"), [])
                    if shs:
                        s_s1[i, j] = float(shs[0]["z_cam"])
            h_grid = np.repeat(h_floor[:, None], 5, axis=1)
            x_s1 = s_s1 - h_grid
            fl = np.zeros((5, 5), dtype=bool)
            fl[:, 1:] = True

            z_acc = {c: np.zeros((5, 5), dtype=np.float64) for c in avail_conds}
            z_raw_acc = {c: np.zeros((5, 5), dtype=np.float64) for c in ("S1", "N2") if c in avail_conds}
            for tag in tags:
                zp = np.load(preds_dir / tag / f"{rdir.name}.npz")
                for i in range(5):
                    bm = ball_masks[i] > 0.5
                    bm_er = ndimage.binary_erosion(bm, iterations=2)
                    bg = (~ndimage.binary_dilation(bm, iterations=4)) & (~sh_excl) & np.isfinite(gt_z) & (gt_z > 0.1) & (gt_z < 30.0)
                    for c in avail_conds:
                        for j in range(5):
                            k = f"{c}_e{i}_d{j}"
                            if k not in zp.files:
                                continue
                            raw = zp[k].astype(np.float64)
                            z_al = align_depth_map(raw, spec.raw_output_type, gt_z, bg, force_align=True)
                            z_acc[c][i, j] += float(np.nanmedian(z_al[bm_er])) / len(tags)
                            if c in z_raw_acc:
                                z_rw = raw if spec.raw_output_type == "metric_depth" else z_al
                                z_raw_acc[c][i, j] += float(np.nanmedian(z_rw[bm_er])) / len(tags)

            for c in avail_conds:
                x_c = x_s1
                if c in ("S2a", "S2b", "S2c"):
                    s_avgw = np.full((5, 5), np.nan)
                    for i in range(5):
                        for j in range(5):
                            shs = sh_lookup.get((c, f"e{i}_d{j}"), [])
                            if shs:
                                zs = np.array([s["z_cam"] for s in shs], dtype=np.float64)
                                es = np.array([s["energy"] for s in shs], dtype=np.float64)
                                s_avgw[i, j] = float(np.sum(zs * es) / np.sum(es))
                    x_c = s_avgw - h_grid
                if "N2" in z_acc:
                    ws_n2, _ = fit_ws_slope(x_c[fl], (z_acc[c] - z_acc["N2"])[fl])
                    room_ws_n2[c].append(ws_n2)
                if "N1" in z_acc:
                    ws_n1, _ = fit_ws_slope(x_c[fl], (z_acc[c] - z_acc["N1"])[fl])
                    room_ws_n1[c].append(ws_n1)

            if "S1" in z_acc and "N2" in z_acc:
                ws_raw, _ = fit_ws_slope(x_s1[fl], (z_raw_acc["S1"] - z_raw_acc["N2"])[fl])
                room_ws_raw_n2.append(ws_raw)
                room_s1_1d.append(fit_ws_slope(x_s1[fl], (z_acc["S1"] - h_grid)[fl])[0])
                room_n2_1d.append(fit_ws_slope(x_s1[fl], (z_acc["N2"] - h_grid)[fl])[0])
                room_n2_2p.append(fit_2pred_shadow(z_acc["N2"][fl], h_grid[fl], s_s1[fl])[1])

        s1_n2, s1_n2_lo, s1_n2_hi = bootstrap_ci(np.array(room_ws_n2.get("S1", [])), np.mean, seed=101)
        s1_n1, s1_n1_lo, s1_n1_hi = bootstrap_ci(np.array(room_ws_n1.get("S1", [])), np.mean, seed=102)
        raw_s1, _, _ = bootstrap_ci(np.array(room_ws_raw_n2), np.mean, seed=107)
        s1_1d_m, _, _ = bootstrap_ci(np.array(room_s1_1d), np.mean, seed=101)
        n2_1d, n2_1d_lo, n2_1d_hi = bootstrap_ci(np.array(room_n2_1d), np.mean, seed=102)
        n2_2p, n2_2p_lo, n2_2p_hi = bootstrap_ci(np.array(room_n2_2p), np.mean, seed=202)
        n2_share = float(n2_1d / s1_1d_m) if (np.isfinite(s1_1d_m) and abs(s1_1d_m) > 1e-8) else float("nan")

        def _cond_mean(cond_name: str) -> float | None:
            """Return room-averaged w_s vs N2 for one lighting condition."""
            arr = np.asarray(room_ws_n2.get(cond_name, []), dtype=np.float64)
            arr = arr[np.isfinite(arr)]
            return _r4(float(arr.mean())) if arr.size else None

        models_out.append({
            "model": mkey,
            "label": spec.label,
            "family": spec.family,
            "s1_vs_n2": _r4(s1_n2),
            "s1_vs_n2_ci": [_r4(s1_n2_lo), _r4(s1_n2_hi)],
            "s1_vs_n1": _r4(s1_n1),
            "s1_vs_n1_ci": [_r4(s1_n1_lo), _r4(s1_n1_hi)],
            "raw_metric_s1": _r4(raw_s1),
            "n2_slope_1d": _r4(n2_1d),
            "n2_slope_1d_ci": [_r4(n2_1d_lo), _r4(n2_1d_hi)],
            "n2_slope_2p": _r4(n2_2p),
            "n2_slope_2p_ci": [_r4(n2_2p_lo), _r4(n2_2p_hi)],
            "n2_share_1d": _r4(n2_share),
            "s2a": _cond_mean("S2a"),
            "s2b": _cond_mean("S2b"),
            "s2c": _cond_mean("S2c"),
            "L_bright": _cond_mean("L"),
            "s3_hard": _cond_mean("S3_hard"),
            "s3_med": _cond_mean("S3_med"),
            "s3_soft": _cond_mean("S3_soft"),
        })

    models_out.sort(key=lambda r: -(r["s1_vs_n2"] if r["s1_vs_n2"] is not None else -999.0))
    return {
        "experiment": "exp1_cast_shadow_lighting",
        "hypothesis": "H1",
        "n_rooms": len(rooms),
        "n_conditions": len(seen_conds) or 10,
        "models": models_out,
    }


def _analyze_flat_renders(stim_dir: Path, preds_dir: Path, model_keys: list[str]) -> dict[str, Any]:
    """Analyze clean repo flat-directory renders produced by ``src/rendering/exp1_rooms.py``."""
    metas = sorted(stim_dir.glob("*_meta.json"))
    records = [(mp.name[: -len("_meta.json")], json.loads(mp.read_text(encoding="utf-8"))) for mp in metas]
    room_ids = sorted({int(m.get("room_idx", 0)) for _, m in records})
    conds = sorted({str(m["condition"]) for _, m in records})
    models_out: list[dict[str, Any]] = []

    for mkey in model_keys:
        spec = MODEL_SPECS[mkey]
        tags = [f"{mkey}_s{s}" for s in (0, 1, 2) if (preds_dir / f"{mkey}_s{s}").is_dir()]
        if not tags and (preds_dir / mkey).is_dir():
            tags = [mkey]
        if not tags:
            continue
        preds_by_tag: list[dict[str, np.ndarray]] = []
        for tag in tags:
            pmap: dict[str, np.ndarray] = {}
            for npz_p in sorted((preds_dir / tag).glob("*.npz")):
                z = np.load(npz_p)
                for k in z.files:
                    pmap[k] = z[k]
            preds_by_tag.append(pmap)

        by_room_cond: dict[tuple[int, str], list[tuple[float, float]]] = {}
        for stem, meta in records:
            gt = np.load(stim_dir / f"{stem}_gt_depth.npy")
            masks = np.load(stim_dir / f"{stem}_masks.npz")
            zbs = [
                ball_depth_readout(pm[stem], gt, masks["ball"], masks["bg"], spec.raw_output_type, force_align=True)
                for pm in preds_by_tag
                if stem in pm
            ]
            if not zbs:
                continue
            by_room_cond.setdefault((int(meta["room_idx"]), str(meta["condition"])), []).append(
                (float(meta["shadow_offset_m"]), float(np.nanmean(zbs)))
            )

        diffs_s1_n2 = []
        for rid in room_ids:
            s1_vals = [z for _, z in by_room_cond.get((rid, "S1"), [])]
            n2_vals = [z for _, z in by_room_cond.get((rid, "N2"), [])]
            if s1_vals and n2_vals:
                diffs_s1_n2.append(float(np.mean(s1_vals) - np.mean(n2_vals)))
        est, lo, hi = bootstrap_ci(np.array(diffs_s1_n2, dtype=np.float64), np.mean, seed=42)
        models_out.append({
            "model": mkey,
            "label": spec.label,
            "family": spec.family,
            "s1_vs_n2": _r4(est),
            "s1_vs_n2_ci": [_r4(lo), _r4(hi)],
            "s1_vs_n1": None,
            "s1_vs_n1_ci": [None, None],
            "raw_metric_s1": _r4(est),
            "n2_slope_1d": None,
            "n2_slope_1d_ci": [None, None],
            "n2_slope_2p": None,
            "n2_slope_2p_ci": [None, None],
            "n2_share_1d": None,
            "s2a": None,
            "s2b": None,
            "s2c": None,
            "L_bright": None,
            "s3_hard": None,
            "s3_med": None,
            "s3_soft": None,
        })

    return {
        "experiment": "exp1_cast_shadow_lighting",
        "hypothesis": "H1",
        "n_rooms": len(room_ids),
        "n_conditions": len(conds),
        "models": models_out,
    }


def main() -> None:
    """CLI entry point for Experiment 1 analysis."""
    parser = argparse.ArgumentParser(description="Analyze Experiment 1 predictions into canonical results JSON.")
    parser.add_argument("--stim-dir", required=True, help="Experiment 1 stimulus directory.")
    parser.add_argument("--preds-dir", required=True, help="Directory of per-model .npz predictions.")
    parser.add_argument("--out", required=True, help="Output JSON path (same schema as results/exp1_cast_shadow_lighting.json).")
    parser.add_argument("--models", default="all", help="'all' or comma-separated model keys.")
    args = parser.parse_args()

    stim_dir = Path(args.stim_dir)
    preds_dir = Path(args.preds_dir)
    keys = (
        [k for k, s in MODEL_SPECS.items() if "exp1" in s.experiments]
        if args.models == "all"
        else [m.strip() for m in args.models.split(",") if m.strip()]
    )

    has_room_dirs = any(d.is_dir() and (d / "masks.npz").exists() for d in stim_dir.iterdir())
    res = _analyze_room_grid_archive(stim_dir, preds_dir, keys) if has_room_dirs else _analyze_flat_renders(stim_dir, preds_dir, keys)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(f"[EXP 1] Analyzed {len(res['models'])} model(s) across {res['n_rooms']} room(s) -> {out_path}")


if __name__ == "__main__":
    main()
