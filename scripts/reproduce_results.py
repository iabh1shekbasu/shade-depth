"""Validate canonical results/*.json, regenerate results/csv/*.csv, and verify raw bootstrap parity."""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from pathlib import Path
from typing import Any

import numpy as np

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.config import REPO_ROOT
from src.stats.bootstrap import bootstrap_ci, holm_bonferroni


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    """Write a clean UTF-8 CSV table with deterministic column ordering."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})


def export_csv_tables(results_dir: Path, csv_dir: Path) -> list[Path]:
    """Regenerate all master CSV summary tables strictly from ``results/*.json``."""
    written: list[Path] = []

    # 1. Model roster (21 checkpoints)
    roster = json.loads((results_dir / "models_21_roster.json").read_text(encoding="utf-8"))
    rows_roster = []
    for m in roster["models"]:
        rows_roster.append({
            "idx": m["idx"],
            "key": m["key"],
            "label": m["label"],
            "family": m["family"],
            "checkpoint": m["checkpoint"],
            "params": m["params"],
            "raw_type": m["raw_type"],
            "experiments": "; ".join(m["experiments"]),
        })
    p = csv_dir / "models_21_roster.csv"
    _write_csv(p, ["idx", "key", "label", "family", "checkpoint", "params", "raw_type", "experiments"], rows_roster)
    written.append(p)

    # 2. Exp 1
    e1 = json.loads((results_dir / "exp1_cast_shadow_lighting.json").read_text(encoding="utf-8"))
    rows_e1 = []
    for m in e1["models"]:
        rows_e1.append({
            "model": m["model"],
            "label": m["label"],
            "family": m["family"],
            "s1_vs_n2": m["s1_vs_n2"],
            "s1_vs_n2_ci_lo": m["s1_vs_n2_ci"][0],
            "s1_vs_n2_ci_hi": m["s1_vs_n2_ci"][1],
            "s1_vs_n1": m["s1_vs_n1"],
            "n2_slope_1d": m["n2_slope_1d"],
            "n2_slope_2p": m["n2_slope_2p"],
            "s2a": m["s2a"],
            "s2b": m["s2b"],
            "s2c": m["s2c"],
            "L_bright": m["L_bright"],
            "s3_hard": m["s3_hard"],
            "s3_med": m["s3_med"],
            "s3_soft": m["s3_soft"],
        })
    p = csv_dir / "exp1_cast_shadow_lighting.csv"
    _write_csv(p, list(rows_e1[0].keys()), rows_e1)
    written.append(p)

    # 3. Exp 2 (Corridors & 6-stage ladder)
    e2 = json.loads((results_dir / "exp2_corridors_and_ladder.json").read_text(encoding="utf-8"))
    rows_e2 = []
    for m in e2["corridors"]:
        rows_e2.append({
            "model": m["model"],
            "label": m["label"],
            "mode": m["mode"],
            "float_R": round(m["float_R"], 4),
            "shadow_R": round(m["shadow_R"], 4),
            "R_GT_corridors": e2["R_GT_corridors"],
        })
    p = csv_dir / "exp2_corridors.csv"
    _write_csv(p, list(rows_e2[0].keys()), rows_e2)
    written.append(p)

    # 4. Exp 3 (SUN397 rotation + 3D footprints)
    e3 = json.loads((results_dir / "exp3_rotation_and_footprints.json").read_text(encoding="utf-8"))
    rows_e3_sun = []
    for m in e3["sun397_models"]:
        rows_e3_sun.append({
            "model": m.get("model", ""),
            "label": m.get("label", ""),
            "protocol": m.get("protocol", ""),
            "params": m.get("params", ""),
            "err180_base": m.get("err180_base", ""),
            "err180_ft": m.get("err180_ft", ""),
            "upright_r": m.get("upright_r", ""),
            "pooled_shift180": m.get("pooled_shift180", m.get("shift180", "")),
            "med_abs_shift": m.get("med_abs_shift", ""),
            "scene_share": m.get("scene_share", ""),
            "pass_90_bar": m.get("pass_90_bar", ""),
        })
    p = csv_dir / "exp3_sun397_rotation.csv"
    _write_csv(p, list(rows_e3_sun[0].keys()), rows_e3_sun)
    written.append(p)

    rows_e3_fp = []
    for m in e3["footprint_models"]:
        rows_e3_fp.append({
            "model": m["model"],
            "label": m["label"],
            "family": m["family"],
            "sphere_frac": m["sphere_frac"],
            "pass_sphere_090": m["pass_sphere_090"],
            "camA_top_acc": m["camA_top_acc"],
            "camA_bot_acc": m["camA_bot_acc"],
            "camA_flip180": m["camA_flip180"],
            "camB_crop_flip180": m["camB_crop_flip180"],
            "camB_full_flip180": m["camB_full_flip180"],
            "phi0_deg": m["phi0_deg"],
            "r2_cosine": m["r2_cosine"],
        })
    p = csv_dir / "exp3_footprints_craters.csv"
    _write_csv(p, list(rows_e3_fp[0].keys()), rows_e3_fp)
    written.append(p)

    # 5. Exp 4 (Moving light, stationary ball)
    e4 = json.loads((results_dir / "exp4_moving_light.json").read_text(encoding="utf-8"))
    rows_e4 = []
    for m in e4["models"]:
        rows_e4.append({
            "key": m["key"],
            "label": m["label"],
            "family": m["family"],
            "G": round(m["G"], 4),
            "pure_ref": round(m["pure_ref"], 3),
            "pure_ref_ci_lo": round(m["pure_ref_ci"][0], 3),
            "pure_ref_ci_hi": round(m["pure_ref_ci"][1], 3),
            "pure_bare": round(m["pure_bare"], 3),
            "orbit_ref": round(m["orbit_ref"], 3),
        })
    p = csv_dir / "exp4_moving_light.csv"
    _write_csv(p, list(rows_e4[0].keys()), rows_e4)
    written.append(p)

    # 6. Exp 5 (Shadow vs size 2x2 factorial across 4 worlds)
    e5 = json.loads((results_dir / "exp5_shadow_vs_size_factorial.json").read_text(encoding="utf-8"))
    rows_e5 = []
    for m in e5["models"]:
        rows_e5.append({
            "model": m["model"],
            "label": m["label"],
            "family": m["family"],
            "n_layouts": m["n_layouts"],
            "b0": m["b0"],
            "bA": m["bA"],
            "bA_ci_lo": m["bA_ci"][0],
            "bA_ci_hi": m["bA_ci"][1],
            "bB": m["bB"],
            "bB_ci_lo": m["bB_ci"][0],
            "bB_ci_hi": m["bB_ci"][1],
            "bAB": m["bAB"],
            "holm_p_bA": m["holm_p_bA"],
            "holm_sig_bA": m["holm_sig_bA"],
            "E1_bA": m["by_world_bA"]["E1"],
            "E2_bA": m["by_world_bA"]["E2"],
            "E3_bA": m["by_world_bA"]["E3"],
            "E4_bA": m["by_world_bA"]["E4"],
        })
    p = csv_dir / "exp5_shadow_vs_size_factorial.csv"
    _write_csv(p, list(rows_e5[0].keys()), rows_e5)
    written.append(p)

    return written


def verify_canonical_invariants(results_dir: Path) -> None:
    """Assert key cross-experiment counts and headline invariants match ``docs/FINAL_RESULTS.md``."""
    roster = json.loads((results_dir / "models_21_roster.json").read_text(encoding="utf-8"))
    assert roster["n_checkpoints"] == 21 and len(roster["models"]) == 21

    e1 = json.loads((results_dir / "exp1_cast_shadow_lighting.json").read_text(encoding="utf-8"))
    assert e1["n_rooms"] == 12 and len(e1["models"]) == 11
    dp1 = next(m for m in e1["models"] if m["model"] == "depthpro")
    assert abs(dp1["s1_vs_n2"] - 0.8556) < 1e-3

    e2 = json.loads((results_dir / "exp2_corridors_and_ladder.json").read_text(encoding="utf-8"))
    assert abs(e2["R_GT_corridors"] - 1.901) < 1e-3 and len(e2["corridors"]) == 6

    e3 = json.loads((results_dir / "exp3_rotation_and_footprints.json").read_text(encoding="utf-8"))
    assert e3["n_sun397_test"] == 30 and e3["n_relief_scenes"] == 40
    assert len(e3["footprint_models"]) == 18

    e4 = json.loads((results_dir / "exp4_moving_light.json").read_text(encoding="utf-8"))
    assert e4["n_layouts"] == 24 and len(e4["models"]) == 14
    assert e4["static_drift_max"] <= 0.0022

    e5 = json.loads((results_dir / "exp5_shadow_vs_size_factorial.json").read_text(encoding="utf-8"))
    assert e5["n_layouts"] == 52 and len(e5["models"]) == 14
    assert sum(1 for m in e5["models"] if m["holm_sig_bA"]) == 12

    p2 = json.loads((results_dir / "survey_v4_model_benchmarks_p2_24.json").read_text(encoding="utf-8"))
    assert p2["n_trials"] == 24 and len(p2["models"]) == 18


def verify_against_raw_archive(
    results_dir: Path,
    raw_exp1: Path | None = None,
    raw_exp5: Path | None = None,
    raw_exp2: Path | None = None,
) -> dict[str, Any]:
    """Re-run bootstrap CIs and summary checks on raw per-unit result JSONs when supplied."""
    report: dict[str, Any] = {"checks": []}

    # Check 1: Exp 1 room-level pull bootstrap parity against results/exp1_cast_shadow_lighting.json
    if raw_exp1 is not None and raw_exp1.exists():
        raw_e1 = json.loads(raw_exp1.read_text(encoding="utf-8"))
        pub_e1 = {m["model"]: m for m in json.loads((results_dir / "exp1_cast_shadow_lighting.json").read_text())["models"]}
        max_est_diff = 0.0
        max_ci_diff = 0.0
        checked = 0
        for entry in raw_e1["models"]:
            mk = entry["model"]
            if mk not in pub_e1 or "S1" not in entry["conditions"]:
                continue
            s1 = entry["conditions"]["S1"]
            per_room = s1.get("per_room_ws_vs_N2")
            if per_room:
                est, lo, hi = bootstrap_ci(np.array(per_room, dtype=np.float64), np.mean, n_resamples=10000, seed=42)
                pub = pub_e1[mk]
                max_est_diff = max(max_est_diff, abs(est - pub["s1_vs_n2"]))
                max_ci_diff = max(max_ci_diff, abs(lo - pub["s1_vs_n2_ci"][0]), abs(hi - pub["s1_vs_n2_ci"][1]))
                checked += 1
        report["checks"].append({"exp": "exp1", "models_checked": checked, "max_est_diff": round(max_est_diff, 5), "max_ci_diff": round(max_ci_diff, 5)})

    # Check 2: Exp 5 Holm-Bonferroni & bA parity against results/exp5_shadow_vs_size_factorial.json
    if raw_exp5 is not None and raw_exp5.exists():
        raw_e2 = json.loads(raw_exp5.read_text(encoding="utf-8"))
        pub_e2 = {m["model"]: m for m in json.loads((results_dir / "exp5_shadow_vs_size_factorial.json").read_text())["models"]}
        raw_p_list = []
        keys_order = []
        max_ba_diff = 0.0
        max_holm_diff = 0.0
        for entry in raw_e2["models"]:
            mk = entry["model"]
            if mk not in pub_e2:
                continue
            pooled = entry["core_2x2"]["pooled"]
            ba_val = float(pooled["bA"])
            max_ba_diff = max(max_ba_diff, abs(ba_val - pub_e2[mk]["bA"]))
            wtest = entry["core_2x2"].get("world_tests", {}).get("bA", {})
            if "omnibus_p_perm" in wtest:
                raw_p_list.append(float(wtest["omnibus_p_perm"]))
                keys_order.append(mk)
        sig_count = 0
        if raw_p_list:
            adj_p, rej = holm_bonferroni(raw_p_list, alpha=0.05)
            sig_count = int(np.sum(rej))
            for mk, p_adj in zip(keys_order, adj_p):
                max_holm_diff = max(max_holm_diff, abs(float(p_adj) - float(pub_e2[mk]["holm_p_bA"])))
            assert sig_count == 12, f"Expected 12 Holm-significant models, got {sig_count}"
        report["checks"].append({
            "exp": "exp5",
            "models_checked": len(keys_order),
            "max_bA_diff": round(max_ba_diff, 5),
            "max_holm_p_diff": round(max_holm_diff, 5),
            "holm_sig_recomputed": sig_count,
        })

    # Check 3: Exp 2 corridor raw ratio parity
    if raw_exp2 is not None and raw_exp2.exists():
        raw_e5 = json.loads(raw_exp2.read_text(encoding="utf-8"))
        pub_e5 = {m["model"]: m for m in json.loads((results_dir / "exp2_corridors_and_ladder.json").read_text())["corridors"]}
        max_r_diff = 0.0
        checked = 0
        for mk, rec in raw_e5.items():
            if mk in pub_e5:
                max_r_diff = max(
                    max_r_diff,
                    abs(float(rec["mean_R_noshadow"]) - pub_e5[mk]["float_R"]),
                    abs(float(rec["mean_R_shadow"]) - pub_e5[mk]["shadow_R"]),
                )
                checked += 1
        report["checks"].append({"exp": "exp2", "models_checked": checked, "max_R_diff": round(max_r_diff, 5)})

    return report


def main() -> None:
    """CLI entry point for reproducing CSV tables and verifying canonical parity."""
    parser = argparse.ArgumentParser(description="Verify results/*.json and regenerate results/csv/*.csv.")
    parser.add_argument("--results-dir", default=str(REPO_ROOT / "results"))
    parser.add_argument("--csv-dir", default=str(REPO_ROOT / "results" / "csv"))
    parser.add_argument("--raw-exp1", default=os.environ.get("RAW_EXP1_JSON", ""))
    parser.add_argument("--raw-exp5", default=os.environ.get("RAW_EXP5_JSON", ""))
    parser.add_argument("--raw-exp2", default=os.environ.get("RAW_EXP2_JSON", ""))
    args = parser.parse_args()

    results_dir = Path(args.results_dir)
    csv_dir = Path(args.csv_dir)
    verify_canonical_invariants(results_dir)
    csvs = export_csv_tables(results_dir, csv_dir)
    print(f"Verified 7 canonical JSON tables and regenerated {len(csvs)} CSV tables in {csv_dir}.")

    if any((args.raw_exp1, args.raw_exp5, args.raw_exp2)):
        rep = verify_against_raw_archive(
            results_dir,
            raw_exp1=Path(args.raw_exp1) if args.raw_exp1 else None,
            raw_exp5=Path(args.raw_exp5) if args.raw_exp5 else None,
            raw_exp2=Path(args.raw_exp2) if args.raw_exp2 else None,
        )
        print("Raw-archive verification:", json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()
