"""Analyze SHADE human study exports against survey/ANALYSIS_PLAN.md.

Accepts both new (P_XXXXXXXX) and earlier (V5_XXXXXXXX) random participant IDs.
Computes per-participant and participant-level bootstrap 95% CIs (10,000 resamples):
- Part 1 (Corridors / Exp 2): geometric mean R, Brunswik ratio (% of truth), and
  Thouless ratio ln(R)/ln(1.901) for shadow off vs shadow on (4 corridors).
- Part 2 (Footprints & Craters / Exp 3): 4-direction bump-answer share (0, 90, 180, 270 deg),
  preferred light direction phi0 (deg), overhead 180-deg flip rate, and upright angled
  front-vs-behind flip rate.
Matches directly against ``results/survey_v5_model_benchmarks.json``.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
R_GT = 1.901
PARTICIPANT_ID_RE = re.compile(r"^(?:P|V5)_[A-Z0-9]{8}$")
DEMO_IDS = {"DEMO_01", "DEMO_V5_01"}


def is_valid_participant_id(pid: str) -> bool:
    """Return True for valid study IDs in either P_XXXXXXXX or V5_XXXXXXXX format."""
    return bool(PARTICIPANT_ID_RE.match(str(pid or "").strip()))


def is_demo_id(pid: str) -> bool:
    return str(pid or "").strip() in DEMO_IDS


def bootstrap_ci(values: list[float], n_boot: int = 10000, seed: int = 42) -> tuple[float, float, float]:
    arr = np.asarray([v for v in values if np.isfinite(v)], dtype=np.float64)
    if arr.size == 0:
        return float("nan"), float("nan"), float("nan")
    mean_v = float(arr.mean())
    if arr.size == 1:
        return mean_v, mean_v, mean_v
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, arr.size, size=(n_boot, arr.size))
    means = arr[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return mean_v, float(lo), float(hi)


def gmean(vals: list[float]) -> float:
    arr = np.asarray([v for v in vals if v > 0], dtype=np.float64)
    return float(np.exp(np.mean(np.log(arr)))) if arr.size else float("nan")


def brunswik_pct(r: float, r_gt: float = R_GT) -> float:
    return ((r - 1.0) / (r_gt - 1.0)) * 100.0 if np.isfinite(r) else float("nan")


def thouless(r: float, r_gt: float = R_GT) -> float:
    return (math.log(r) / math.log(r_gt)) if (np.isfinite(r) and r > 0) else float("nan")


def score_part1_participant(p1: dict[str, Any]) -> dict[str, Any]:
    r_gt = float(p1.get("meta", {}).get("R_GT", R_GT))
    trials = p1.get("trials", [])
    catches = [t for t in trials if t.get("is_catch")]
    n_catch_fail = sum(1 for t in catches if t.get("catch_failed"))
    flagged = n_catch_fail >= 2

    main = [t for t in trials if not t.get("practice") and not t.get("is_catch")]
    r_off = gmean([t["s_final"] / t["far_scale"] for t in main if t.get("condition") == "shadow_off"])
    r_on = gmean([t["s_final"] / t["far_scale"] for t in main if t.get("condition") == "shadow_on"])
    return {
        "participant_id": p1.get("meta", {}).get("participant_id", "UNKNOWN"),
        "flagged": flagged,
        "n_catch_failed": n_catch_fail,
        "R_shadow_off": r_off,
        "R_shadow_on": r_on,
        "brunswik_pct_shadow_off": brunswik_pct(r_off, r_gt),
        "brunswik_pct_shadow_on": brunswik_pct(r_on, r_gt),
        "thouless_shadow_off": thouless(r_off, r_gt),
        "thouless_shadow_on": thouless(r_on, r_gt),
        "delta_brunswik_pct": brunswik_pct(r_on, r_gt) - brunswik_pct(r_off, r_gt),
        "delta_thouless": thouless(r_on, r_gt) - thouless(r_off, r_gt),
    }


def score_part2_participant(p2: dict[str, Any]) -> dict[str, Any]:
    trials = p2.get("trials", [])
    catches = [t for t in trials if t.get("is_catch")]
    n_catch_fail = sum(1 for t in catches if not t.get("correct"))
    flagged = n_catch_fail >= 2

    main = [t for t in trials if not t.get("is_practice") and not t.get("is_catch")]
    overhead = [t for t in main if t.get("camera") == "camA_nadir"]
    bump_share: dict[str, float] = {}
    for d in (0, 90, 180, 270):
        sub = [t for t in overhead if int(t["bright_dir_deg"]) == d]
        bump_share[str(d)] = (sum(1 for t in sub if t.get("response") == "bump") / len(sub)) if sub else float("nan")

    vx = bump_share["0"] - bump_share["180"]
    vy = bump_share["90"] - bump_share["270"]
    phi0_deg = math.degrees(math.atan2(vy, vx)) if math.hypot(vx, vy) > 1e-9 else float("nan")

    by_pair: dict[str, list[dict[str, Any]]] = {}
    for t in main:
        by_pair.setdefault(t["pair_id"], []).append(t)

    def flip_rate(subset: str) -> float:
        ps = [items for items in by_pair.values() if len(items) == 2 and items[0].get("subset") == subset]
        if not ps:
            return float("nan")
        return sum(1 for a, b in ps if a.get("response") != b.get("response")) / len(ps)

    cam_a_all_ps = [items for items in by_pair.values() if len(items) == 2 and items[0].get("camera") == "camA_nadir"]
    cam_a_all_flip = (
        sum(1 for a, b in cam_a_all_ps if a.get("response") != b.get("response")) / len(cam_a_all_ps)
        if cam_a_all_ps else float("nan")
    )
    return {
        "participant_id": p2.get("meta", {}).get("participant_id", "UNKNOWN"),
        "flagged": flagged,
        "n_catch_failed": n_catch_fail,
        "bump_share_4dir": bump_share,
        "phi0_4dir_deg": phi0_deg,
        "camA_topbot_flip": flip_rate("camA_topbot"),
        "camA_all_flip": cam_a_all_flip,
        "camB_frontback_flip": flip_rate("camB_frontback"),
    }


RESPONSE_FORMS = {"part1-corridors": "part1", "part2-footprints": "part2"}


def read_exports(directory: Path) -> Iterator[dict[str, Any]]:
    """Yield JSON bundles and Netlify answer rows, never consent records."""
    for path in sorted(directory.glob("*.json")):
        yield json.loads(path.read_text(encoding="utf-8"))

    for path in sorted(directory.glob("*.csv")):
        stem = path.stem.lower()
        part = next((key for form, key in RESPONSE_FORMS.items()
                     if stem == form or stem.startswith((form + "-", form + "_", form + " "))), None)
        if part is None:
            continue
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            headers = {h.strip().lower().replace(" ", "_"): h for h in reader.fieldnames or []}
            if "payload" not in headers:
                raise ValueError(f"{path.name}: missing payload column")
            for row in reader:
                try:
                    data = json.loads(row[headers["payload"]] or "")
                    if not isinstance(data, dict) or not isinstance(data.get("trials"), list):
                        raise ValueError("expected a survey response")
                    meta = data.setdefault("meta", {})
                    column_id = (row.get(headers.get("participant_id", "")) or "").strip()
                    pid = meta.get("participant_id") or column_id
                    if not pid or (column_id and column_id != pid):
                        raise ValueError("missing or inconsistent participant ID")
                    meta["participant_id"] = pid
                except (TypeError, ValueError, AttributeError) as exc:
                    raise ValueError(f"{path.name}, line {reader.line_num}: invalid response payload or ID") from exc
                yield {"participant_id": pid, part: data}


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze SHADE human study participant JSON or Netlify CSV exports.")
    parser.add_argument("--input-dir", type=Path, required=True, help="Directory containing JSON bundles or part1-corridors.csv and part2-footprints.csv.")
    parser.add_argument("--out", type=Path, default=None, help="Optional JSON output path.")
    args = parser.parse_args()

    p1_rows, p2_rows = [], []
    skipped_demo = 0
    for obj in read_exports(args.input_dir):
        pid = obj.get("participant_id") or (obj.get("part1") or {}).get("meta", {}).get("participant_id", "")
        if is_demo_id(pid):
            skipped_demo += 1
            continue
        if "part1" in obj and obj["part1"]:
            p1_rows.append(score_part1_participant(obj["part1"]))
        if "part2" in obj and obj["part2"]:
            p2_rows.append(score_part2_participant(obj["part2"]))

    v1 = [r for r in p1_rows if not r["flagged"]]
    v2 = [r for r in p2_rows if not r["flagged"]]

    summary = {
        "n_part1_total": len(p1_rows),
        "n_part1_valid": len(v1),
        "n_part2_total": len(p2_rows),
        "n_part2_valid": len(v2),
        "n_skipped_demo": skipped_demo,
        "id_formats_seen": sorted({r["participant_id"].split("_", 1)[0] for r in p1_rows if "_" in r["participant_id"]}),
        "part1_group": {
            k: bootstrap_ci([r[k] for r in v1])
            for k in ("brunswik_pct_shadow_off", "brunswik_pct_shadow_on", "thouless_shadow_off", "thouless_shadow_on", "delta_brunswik_pct", "delta_thouless")
        },
        "part2_group": {
            "camA_topbot_flip": bootstrap_ci([r["camA_topbot_flip"] for r in v2]),
            "camA_all_flip": bootstrap_ci([r["camA_all_flip"] for r in v2]),
            "camB_frontback_flip": bootstrap_ci([r["camB_frontback_flip"] for r in v2]),
            "bump_share_0": bootstrap_ci([r["bump_share_4dir"]["0"] for r in v2]),
            "bump_share_90": bootstrap_ci([r["bump_share_4dir"]["90"] for r in v2]),
            "bump_share_180": bootstrap_ci([r["bump_share_4dir"]["180"] for r in v2]),
            "bump_share_270": bootstrap_ci([r["bump_share_4dir"]["270"] for r in v2]),
        },
    }
    txt = json.dumps(summary, indent=2)
    print(txt)
    if args.out:
        args.out.write_text(txt + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
