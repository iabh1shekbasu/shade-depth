"""Validate canonical final results/*_final.json and regenerate clean CSV summary tables."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.config import REPO_ROOT  # noqa: E402


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    """Write a clean UTF-8 CSV table with deterministic column ordering."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})


def export_csv_tables(results_dir: Path, csv_dir: Path) -> list[Path]:
    """Regenerate all final CSV summary tables strictly from ``results/*_final.json``."""
    written: list[Path] = []

    roster = json.loads((results_dir / "models_21_roster_final.json").read_text(encoding="utf-8"))
    p = csv_dir / "models_21_roster_final.csv"
    _write_csv(
        p,
        ["idx", "key", "label", "family", "checkpoint", "params", "raw_type", "experiments"],
        [{**m, "experiments": "; ".join(m["experiments"])} for m in roster["models"]],
    )
    written.append(p)

    e1 = json.loads((results_dir / "exp1_cast_shadows_final.json").read_text(encoding="utf-8"))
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

    e2 = json.loads((results_dir / "exp2_corridors_final.json").read_text(encoding="utf-8"))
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

    e3 = json.loads((results_dir / "exp3_light_from_above_final.json").read_text(encoding="utf-8"))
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

    e4 = json.loads((results_dir / "exp4_moving_light_final.json").read_text(encoding="utf-8"))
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

    e5 = json.loads((results_dir / "exp5_shadow_vs_size_final.json").read_text(encoding="utf-8"))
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


def verify_canonical_invariants(results_dir: Path) -> None:
    """Assert key cross-experiment counts and headline invariants across all final JSON tables."""
    roster = json.loads((results_dir / "models_21_roster_final.json").read_text(encoding="utf-8"))
    assert roster["n_checkpoints"] == 21 and len(roster["models"]) == 21

    e1 = json.loads((results_dir / "exp1_cast_shadows_final.json").read_text(encoding="utf-8"))
    assert e1["n_rooms"] == 12 and e1["n_conditions"] == 9 and e1["n_posed_images"] == 2700
    assert len(e1["models"]) == 11
    dp1 = next(m for m in e1["models"] if m["model"] == "depthpro")
    assert abs(dp1["s1_vs_n2"] - 0.8556) < 1e-3

    e2 = json.loads((results_dir / "exp2_corridors_final.json").read_text(encoding="utf-8"))
    assert e2["n_corridors"] == 4 and abs(e2["R_GT"] - 1.901) < 1e-3 and len(e2["corridors"]) == 11
    assert {m["model"] for m in e2["corridors"]} == {m["model"] for m in e1["models"]}
    assert e2["improved_pairs"] == 40
    assert all(len(m["per_corridor"]) == 4 and m["mae_ratio_on"] < m["mae_ratio_off"] for m in e2["corridors"])
    assert e2["conditions"] == ["shadow_off", "shadow_on"]

    e3 = json.loads((results_dir / "exp3_light_from_above_final.json").read_text(encoding="utf-8"))
    assert e3["n_relief_scenes"] == 40 and len(e3["footprint_models"]) == 18
    assert len(e3["sun397_rotation_finetune"]["models"]) == 3
    assert all(len(m["bump_share_24"]) == 24 for m in e3["footprint_models"])

    e4 = json.loads((results_dir / "exp4_moving_light_final.json").read_text(encoding="utf-8"))
    assert e4["n_layouts"] == 24 and len(e4["models"]) == 14
    assert e4["static_drift_max"] <= 0.0022

    e5 = json.loads((results_dir / "exp5_shadow_vs_size_final.json").read_text(encoding="utf-8"))
    assert e5["n_layouts"] == 52 and len(e5["models"]) == 14
    assert sum(1 for m in e5["models"] if m["holm_sig_bA"]) == 12

    s5 = json.loads((results_dir / "survey_v5_model_benchmarks.json").read_text(encoding="utf-8"))
    assert len(s5["part1_corridors"]["models"]) == 6
    assert s5["part2_footprints"]["n_main_trials"] == 32 and len(s5["part2_footprints"]["models"]) == 18


def main() -> None:
    """CLI entry point for verifying final JSON tables and regenerating final CSV tables."""
    parser = argparse.ArgumentParser(description="Verify results/*_final.json and regenerate results/csv/*_final.csv.")
    parser.add_argument("--results-dir", default=str(REPO_ROOT / "results"))
    parser.add_argument("--csv-dir", default=str(REPO_ROOT / "results" / "csv"))
    args = parser.parse_args()

    results_dir = Path(args.results_dir)
    csv_dir = Path(args.csv_dir)
    verify_canonical_invariants(results_dir)
    csvs = export_csv_tables(results_dir, csv_dir)
    print(f"Verified 7 final JSON tables and regenerated {len(csvs)} CSV tables in {csv_dir}.")


if __name__ == "__main__":
    main()
