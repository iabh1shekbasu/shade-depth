#!/usr/bin/env python3
"""Pre-registered analysis pipeline for Human Survey v4 (Part 1 Size + Part 2 Relief).

Reads Netlify Forms CSV exports (``v4-part1-size.csv`` and ``v4-part2-relief.csv``) or
directories of ID-only ``.json`` backups, excludes catch-flagged participants, and computes
participant-level bootstrap 95% CIs (10,000 resamples) matched against ``results/survey_v4_model_benchmarks_p2_24.json``.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

SURVEY_DIR = Path(__file__).resolve().parent
REPO_ROOT = SURVEY_DIR.parent
R_GT = 1.9016


def boot_ci(
    vals: list[float],
    n_boot: int = 10000,
    seed: int = 42,
    geom: bool = False,
) -> tuple[float | None, list[float | None]]:
    """Compute mean or geometric-mean percentile bootstrap 95% CI across participants."""
    v = np.asarray([x for x in vals if x is not None and np.isfinite(x)], dtype=np.float64)
    if len(v) == 0:
        return None, [None, None]
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(v), size=(n_boot, len(v)))
    if geom:
        lv = np.log(np.clip(v, 1e-6, None))
        pt = float(np.exp(lv.mean()))
        lo, hi = np.percentile(np.exp(lv[idx].mean(axis=1)), [2.5, 97.5])
    else:
        pt = float(v.mean())
        lo, hi = np.percentile(v[idx].mean(axis=1), [2.5, 97.5])
    return round(pt, 4), [round(float(lo), 4), round(float(hi), 4)]


def load_submissions(src: Path, part_key: str) -> list[dict[str, Any]]:
    """Load ID-only submissions from a Netlify CSV export or directory of JSON backups.

    Raises AssertionError if ``participant_name`` appears anywhere in a response payload.
    """
    subs: list[dict[str, Any]] = []
    if not src.exists():
        return subs
    if src.is_file() and src.suffix.lower() == ".csv":
        with src.open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                raw = row.get("payload", "").strip()
                if not raw:
                    continue
                obj = json.loads(raw)
                assert "participant_name" not in json.dumps(obj), "PRIVACY VIOLATION: name found in response payload!"
                subs.append(obj)
    elif src.is_dir():
        for jf in sorted(src.glob("*.json")):
            obj = json.loads(jf.read_text(encoding="utf-8"))
            if part_key in obj:
                if obj[part_key] is None:
                    continue
                obj = obj[part_key]
            else:
                ver = str(obj.get("meta", {}).get("version", ""))
                if part_key == "part2" and "part2" not in ver and "relief" not in ver:
                    continue
                if part_key == "part1" and ("part2" in ver or "relief" in ver):
                    continue
            if "trials" not in obj:
                continue
            assert "participant_name" not in json.dumps(obj), "PRIVACY VIOLATION: name found in response file!"
            subs.append(obj)
    dedup: dict[str, dict[str, Any]] = {}
    for sub in subs:
        pid = sub.get("meta", {}).get("participant_id", "UNKNOWN")
        ts = str(sub.get("meta", {}).get("finished", ""))
        if pid not in dedup or ts >= str(dedup[pid].get("meta", {}).get("finished", "")):
            dedup[pid] = sub
    return list(dedup.values())


def analyze_part1(subs: list[dict[str, Any]]) -> dict[str, Any]:
    """Analyze Survey v4 Part 1 (size-matching ladder) with catch exclusion and geometric bootstrap CIs."""
    stages = ["blank", "scrambled", "ponzo", "wire", "clay", "pbr"]
    conds = [f"{lv}|{tg}" for lv in stages for tg in ("sphere", "sphere_shadow")]
    n_total = len(subs)
    n_excl_catch, n_excl_incomp = 0, 0
    valid: list[dict[str, Any]] = []
    for sub in subs:
        main = [t for t in sub.get("trials", []) if not t.get("practice") and not t.get("is_catch")]
        catches = [t for t in sub.get("trials", []) if t.get("is_catch")]
        if len(main) < 30:
            n_excl_incomp += 1
            continue
        n_fail = sum(1 for t in catches if abs(math.log(max(float(t["pse"]), 1e-6))) > math.log(1.25))
        if n_fail >= 2:
            n_excl_catch += 1
            continue
        valid.append(sub)

    per_stage: dict[str, Any] = {}
    for lv in stages:
        p_r: list[float] = []
        for sub in valid:
            vals = [
                float(t["pse"])
                for t in sub["trials"]
                if not t.get("practice") and not t.get("is_catch") and t.get("level") == lv and t.get("pse", 0) > 0
            ]
            if vals:
                p_r.append(float(np.exp(np.mean(np.log(vals)))))
        r_pt, r_ci = boot_ci(p_r, geom=True)
        pct_pt = round((r_pt - 1.0) / (R_GT - 1.0) * 100.0, 2) if r_pt is not None else None
        pct_ci = [round((x - 1.0) / (R_GT - 1.0) * 100.0, 2) for x in r_ci] if r_ci[0] is not None else [None, None]
        per_stage[lv] = {"R": r_pt, "R_ci": r_ci, "pct_of_truth": pct_pt, "pct_of_truth_ci": pct_ci, "n_participants": len(p_r)}

    per_cond: dict[str, Any] = {}
    for cond in conds:
        p_r = []
        for sub in valid:
            vals = [
                float(t["pse"])
                for t in sub["trials"]
                if not t.get("practice") and not t.get("is_catch") and t.get("cond") == cond and t.get("pse", 0) > 0
            ]
            if vals:
                p_r.append(float(np.exp(np.mean(np.log(vals)))))
        r_pt, r_ci = boot_ci(p_r, geom=True)
        pct_pt = round((r_pt - 1.0) / (R_GT - 1.0) * 100.0, 2) if r_pt is not None else None
        pct_ci = [round((x - 1.0) / (R_GT - 1.0) * 100.0, 2) for x in r_ci] if r_ci[0] is not None else [None, None]
        per_cond[cond] = {"R": r_pt, "R_ci": r_ci, "pct_of_truth": pct_pt, "pct_of_truth_ci": pct_ci, "n_participants": len(p_r)}

    return {
        "N_total": n_total,
        "N_excluded_catch": n_excl_catch,
        "N_excluded_incomplete": n_excl_incomp,
        "N_included": len(valid),
        "R_GT": R_GT,
        "per_stage": per_stage,
        "per_condition": per_cond,
    }


def analyze_part2(subs: list[dict[str, Any]]) -> dict[str, Any]:
    """Analyze Survey v4 Part 2 (24 balanced footprints/craters) with catch exclusion and flip rates."""
    n_total = len(subs)
    n_excl_catch, n_excl_incomp = 0, 0
    valid: list[dict[str, Any]] = []
    for sub in subs:
        main = [t for t in sub.get("trials", []) if not t.get("is_practice") and not t.get("is_catch")]
        catches = [t for t in sub.get("trials", []) if t.get("is_catch")]
        if len(main) < 24:
            n_excl_incomp += 1
            continue
        n_fail = sum(1 for t in catches if not t.get("correct"))
        if n_fail >= 2:
            n_excl_catch += 1
            continue
        valid.append(sub)

    cell_keys = [
        f"{cam}__{lt}__rot{rot:03d}"
        for cam in ("camA_nadir", "camB_oblique")
        for lt in ("top", "bottom")
        for rot in (0, 180)
    ]
    cells: dict[str, Any] = {}
    for ck in cell_keys:
        cam, lt, rstr = ck.split("__")
        rot = int(rstr[3:])
        p_acc: list[float] = []
        p_rt: list[float] = []
        for sub in valid:
            ts = [
                t
                for t in sub["trials"]
                if not t.get("is_practice")
                and not t.get("is_catch")
                and t["camera"] == cam
                and t["eff_image_light"] == lt
                and int(t["rot_deg"]) == rot
            ]
            if ts:
                p_acc.append(float(np.mean([1.0 if t["correct"] else 0.0 for t in ts])))
                p_rt.append(float(np.median([t["rt_ms"] for t in ts])))
        pt, ci = boot_ci(p_acc, geom=False)
        cells[ck] = {"acc": pt, "acc_ci": ci, "med_rt_ms": round(float(np.median(p_rt)), 1) if p_rt else None}

    flips: dict[str, Any] = {}
    for cam in ("camA_nadir", "camB_oblique"):
        p_fl: list[float] = []
        for sub in valid:
            by_pair: dict[str, dict[int, str]] = {}
            for t in sub["trials"]:
                if not t.get("is_practice") and not t.get("is_catch") and t["camera"] == cam:
                    by_pair.setdefault(t["pair_id"], {})[int(t["rot_deg"])] = t["response"]
            fl = [1.0 if d[0] != d[180] else 0.0 for d in by_pair.values() if 0 in d and 180 in d]
            if fl:
                p_fl.append(float(np.mean(fl)))
        pt, ci = boot_ci(p_fl, geom=False)
        flips[cam] = {"flip180": pt, "flip180_ci": ci}

    pooled_light: dict[str, Any] = {}
    for cam in ("camA_nadir", "camB_oblique"):
        for lt in ("top", "bottom"):
            p_acc = []
            for sub in valid:
                ts = [
                    t
                    for t in sub["trials"]
                    if not t.get("is_practice")
                    and not t.get("is_catch")
                    and t["camera"] == cam
                    and t["eff_image_light"] == lt
                ]
                if ts:
                    p_acc.append(float(np.mean([1.0 if t["correct"] else 0.0 for t in ts])))
            pt, ci = boot_ci(p_acc, geom=False)
            pooled_light[f"{cam}__{lt}"] = {"acc": pt, "acc_ci": ci}

    return {
        "N_total": n_total,
        "N_excluded_catch": n_excl_catch,
        "N_excluded_incomplete": n_excl_incomp,
        "N_included": len(valid),
        "cells": cells,
        "pooled_light": pooled_light,
        "flips": flips,
    }


def main() -> None:
    """CLI entry point for analyzing Survey v4 human exports."""
    parser = argparse.ArgumentParser(description="Analyze Survey v4 Part 1 and Part 2 exports.")
    parser.add_argument("--part1", type=Path, required=True, help="Path to v4-part1-size.csv or backup directory.")
    parser.add_argument("--part2", type=Path, required=True, help="Path to v4-part2-relief.csv or backup directory.")
    parser.add_argument("--out", type=Path, required=True, help="Output path for aggregated JSON summary.")
    args = parser.parse_args()

    p1 = analyze_part1(load_submissions(args.part1, "part1"))
    p2 = analyze_part2(load_submissions(args.part2, "part2"))
    bench_path = REPO_ROOT / "results" / "survey_v4_model_benchmarks_p2_24.json"
    out = {
        "version": "cycles-size-task-v4",
        "part1": p1,
        "part2": p2,
        "model_benchmarks_p2_24_available": bench_path.exists(),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
