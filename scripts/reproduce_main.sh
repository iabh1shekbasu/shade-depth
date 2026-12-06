#!/usr/bin/env bash
# Level (a) CPU-only reproduction of SHADE final results (Exps 1 to 5 in presentation order).
# No GPU and no Blender required: recomputes every experiment from packaged per-unit measurements
# (shade_eval_bundle_v1.tar.gz automatically fetched to SHADE_DATA_DIR or data/), regenerates all CSV tables
# and 5 figures, diffs against results/*_final.json, and prints PASS or FAIL per experiment.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="${REPO_DIR}:${PYTHONPATH:-}"
ENV_PYTHON="${ENV_PYTHON:-python3}"
DATA_DIR="${SHADE_DATA_DIR:-${REPO_DIR}/data}"
OUT_DIR="${REPRO_OUT_DIR:-$(mktemp -d "${TMPDIR:-/tmp}/shade_repro_main_XXXXXX")}"

"${ENV_PYTHON}" "${REPO_DIR}/scripts/download_data.py" --data-dir "${DATA_DIR}"

echo "=== SHADE Final Results CPU Reproduction (Exps 1 to 5) ==="
echo "Repo:    ${REPO_DIR}"
echo "DataDir: ${DATA_DIR}"
echo "OutDir:  ${OUT_DIR}"

"${ENV_PYTHON}" - "${REPO_DIR}" "${DATA_DIR}" "${OUT_DIR}" <<'PYEOF'
import json
import math
import sys
from pathlib import Path
import numpy as np

repo = Path(sys.argv[1])
data_dir = Path(sys.argv[2])
out_dir = Path(sys.argv[3])
out_dir.mkdir(parents=True, exist_ok=True)
res_dir = repo / "results"

from src.measure.exp1_metrics import fit_2pred_shadow, fit_ws_slope
from src.measure.exp2_metrics import brunswik_ratio, thouless_ratio
from src.measure.exp3_metrics import compute_flip180_rate, fit_cosine_tuning
from src.measure.exp4_metrics import exp4_per_version_metrics, signed_false_motion_over_gain
from src.measure.exp5_metrics import WORLD_ORDER, analyze_exp5_world_heterogeneity, holm_across_models
from src.models.registry import MODEL_SPECS
from src.stats.bootstrap import bootstrap_ci

all_pass = True

# --- Exp 1 (H1): Cast shadows (9 natural conditions) ---
e1_ref = json.loads((res_dir / "exp1_cast_shadows_final.json").read_text(encoding="utf-8"))
b1 = json.loads((data_dir / "exp1" / "per_room_readouts.json").read_text(encoding="utf-8"))
fl = np.zeros((5, 5), dtype=bool)
fl[:, 1:] = True
e1_max_diff = 0.0
for ref in e1_ref["models"]:
    mk = ref["model"]
    r_ws, r_n2, r_n2_2p = [], [], []
    for rrec in b1["rooms"]:
        h_grid = np.repeat(np.array(rrec["h_floor"], dtype=np.float64)[:, None], 5, axis=1)
        s_s1 = np.array(rrec["s_s1"], dtype=np.float64)
        x_s1 = s_s1 - h_grid
        mdata = rrec["models"][mk]
        z_src = mdata["z_aligned"] if "z_aligned" in mdata else mdata
        z_s1 = np.array(z_src["S1"], dtype=np.float64)
        z_n2 = np.array(z_src["N2"], dtype=np.float64)
        r_ws.append(fit_ws_slope(x_s1[fl], (z_s1 - z_n2)[fl])[0])
        r_n2.append(fit_ws_slope(x_s1[fl], (z_n2 - h_grid)[fl])[0])
        r_n2_2p.append(fit_2pred_shadow(z_n2[fl], h_grid[fl], s_s1[fl])[1])
    ws_m, _, _ = bootstrap_ci(np.array(r_ws), np.mean, n_resamples=10000, seed=101)
    n2_m, _, _ = bootstrap_ci(np.array(r_n2), np.mean, n_resamples=10000, seed=102)
    n2_2p_m, _, _ = bootstrap_ci(np.array(r_n2_2p), np.mean, n_resamples=10000, seed=202)
    e1_max_diff = max(
        e1_max_diff,
        abs(round(ws_m, 4) - ref["s1_vs_n2"]),
        abs(round(n2_m, 4) - ref["n2_slope_1d"]),
        abs(round(n2_2p_m, 4) - ref["n2_slope_2p"]),
    )
ok1 = e1_max_diff <= 0.0005
all_pass &= ok1
print(f"[{'PASS' if ok1 else 'FAIL'}] Exp 1 (H1 Cast shadows)     : max_abs_diff={e1_max_diff:.6f}")

# --- Exp 2 (H1): Corridors (shadow off vs shadow on, Brunswik & Thouless) ---
e2_ref = json.loads((res_dir / "exp2_corridors_final.json").read_text(encoding="utf-8"))
b2 = json.loads((data_dir / "exp2" / "corridors_meas.json").read_text(encoding="utf-8"))
from src.corridor_runs import add_corridor_runs
add_corridor_runs(b2, res_dir)
r_gt = float(b2["R_GT_corridors"])
e2_max_diff = 0.0
for ref in e2_ref["corridors"]:
    mk = ref["model"]
    rows = b2["corridors_per_model"][mk]["rows"]
    m_off = float(np.mean([float(r["R_noshadow"]) for r in rows]))
    m_on = float(np.mean([float(r["R_shadow"]) for r in rows]))
    e2_max_diff = max(
        e2_max_diff,
        abs(round(m_off, 4) - ref["shadow_off_R"]),
        abs(round(m_on, 4) - ref["shadow_on_R"]),
        abs(round(brunswik_ratio(m_off, r_gt) * 100.0, 2) - ref["pct_of_truth_shadow_off"]),
        abs(round(brunswik_ratio(m_on, r_gt) * 100.0, 2) - ref["pct_of_truth_shadow_on"]),
        abs(round(thouless_ratio(m_off, r_gt), 4) - ref["thouless_shadow_off"]),
        abs(round(thouless_ratio(m_on, r_gt), 4) - ref["thouless_shadow_on"]),
    )
ok2 = e2_max_diff <= 0.02
all_pass &= ok2
print(f"[{'PASS' if ok2 else 'FAIL'}] Exp 2 (H1 Corridors)        : max_abs_diff={e2_max_diff:.6f}")

# --- Exp 3 (H2): Light from above (40 footprints/craters, upright angled front-vs-back) ---
e3_ref = json.loads((res_dir / "exp3_light_from_above_final.json").read_text(encoding="utf-8"))
cc = json.loads((data_dir / "exp3" / "core_and_crop_meas.json").read_text(encoding="utf-8"))
full_dir = data_dir / "exp3" / "full_meas"
e3_max_diff = 0.0
for ref in e3_ref["footprint_models"]:
    mk = ref["model"]
    spec = MODEL_SPECS[mk]
    tags = [f"{mk}_s{s}" for s in (0, 1, 2) if (full_dir / f"{mk}_s{s}").is_dir()] or [mk]
    phi0s, r2s = [], []
    for tag in tags:
        az0, y0 = [], []
        for fp in sorted((full_dir / tag).glob("S*.json")):
            obj = json.loads(fp.read_text(encoding="utf-8"))
            ts = float(obj["meta"]["sign"])
            rows = [x for x in obj["rows"] if x["cam"] == "camA_nadir" and x["el"] == 35 and x["rot"] == 0 and x["primary"] is not None and (spec.is_normal or abs(float(x["primary"])) <= 500.0)]
            if len(rows) < 12:
                continue
            az0.append(np.array([x["eff_az"] for x in rows], dtype=np.float64))
            ys = np.array([float(x["primary"]) * ts for x in rows], dtype=np.float64)
            y0.append((ys - float(np.mean(ys))) / max(float(np.std(ys)), 1e-6))
        f0 = fit_cosine_tuning(np.concatenate(az0), np.concatenate(y0), min_unique_angles=8)
        phi0s.append(f0["phi_deg"])
        r2s.append(f0["r2"])
    e3_max_diff = max(e3_max_diff, abs(round(float(np.mean(phi0s)), 2) - ref["phi0_deg"]), abs(round(float(np.mean(r2s)), 4) - ref["r2_cosine"]))

    fla, flb, flc = [], [], []
    for srec in cc["scenes"]:
        # Cam A rot180
        va = []
        for tag_d in srec["core"].get(mk, {}).values():
            for az in (0, 180):
                v0, v1 = tag_d.get(f"camA_nadir__el35_az{az:03d}__rot000"), tag_d.get(f"camA_nadir__el35_az{az:03d}__rot180")
                if v0 is not None and v1 is not None and abs(v0) > 1e-7 and abs(v1) > 1e-7 and (spec.is_normal or (abs(v0) <= 500.0 and abs(v1) <= 500.0)):
                    va.append(float((v0 > 0) != (v1 > 0)))
        if va:
            fla.append(float(np.mean(va)))
        # Cam B upright front (az0) vs back (az180)
        vb = []
        for tag_d in srec["core"].get(mk, {}).values():
            v0, v1 = tag_d.get("camB_oblique__el35_az000__rot000"), tag_d.get("camB_oblique__el35_az180__rot000")
            if v0 is not None and v1 is not None and abs(v0) > 1e-7 and abs(v1) > 1e-7 and (spec.is_normal or (abs(v0) <= 500.0 and abs(v1) <= 500.0)):
                vb.append(float((v0 > 0) != (v1 > 0)))
        if vb:
            flb.append(float(np.mean(vb)))
        # Cropped Cam B upright front (az0) vs back (az180)
        vc = []
        for tag_d in srec["crop"].get(mk, {}).values():
            v0, v1 = tag_d.get("az000_rot000"), tag_d.get("az180_rot000")
            if v0 is not None and v1 is not None and abs(v0) > 1e-7 and abs(v1) > 1e-7 and (spec.is_normal or (abs(v0) <= 500.0 and abs(v1) <= 500.0)):
                vc.append(float((v0 > 0) != (v1 > 0)))
        if vc:
            flc.append(float(np.mean(vc)))
    fa, _ = compute_flip180_rate(fla, n_boot=10000, seed=335)
    fb, _ = compute_flip180_rate(flb, n_boot=10000, seed=402)
    fc, _ = compute_flip180_rate(flc, n_boot=10000, seed=403)
    e3_max_diff = max(
        e3_max_diff,
        abs(round(fa, 4) - ref["camA_flip180"]),
        abs(round(fb, 4) - ref["camB_full_front_vs_back_flip"]),
        abs(round(fc, 4) - ref["camB_crop_front_vs_back_flip"]),
    )
ok3 = e3_max_diff <= 0.02
all_pass &= ok3
print(f"[{'PASS' if ok3 else 'FAIL'}] Exp 3 (H2 Light from above) : max_abs_diff={e3_max_diff:.6f}")

# --- Exp 4 (H2): Moving light (orbiting sun with +3 poles) ---
e4_ref = json.loads((res_dir / "exp4_moving_light_final.json").read_text(encoding="utf-8"))
metas_o = {int(d.name[1:]): json.loads((d / "meta.json").read_text(encoding="utf-8")) for d in sorted((data_dir / "exp4" / "stim_orbit").iterdir()) if d.is_dir() and d.name.startswith("L")}
def _load_m4(mk, mdir):
    out = [json.loads((mdir / f"meas_{mk}_s{s}.json").read_text(encoding="utf-8")) for s in (0, 1, 2) if (mdir / f"meas_{mk}_s{s}.json").exists()]
    if out:
        return out
    p = mdir / f"meas_{mk}.json"
    return [json.loads(p.read_text(encoding="utf-8"))] if p.exists() else []
def _sum_m4(metas, mdir, mk):
    objs = _load_m4(mk, mdir)
    ar_l, an_l, g_l = [], [], []
    for li in sorted(metas):
        s_ar, s_an, s_g = [], [], []
        for obj in objs:
            lay = obj.get("layouts", {}).get(str(li))
            if not lay:
                continue
            vrows = [exp4_per_version_metrics(metas[li], lay[v], align="g") for v in ("orig", "mirror") if v in lay]
            s_ar.append(float(np.nanmean([r["A_light_ref"] for r in vrows])))
            s_an.append(float(np.nanmean([r["A_light_noref"] for r in vrows])))
            s_g.append(float(np.nanmean([r["G"] for r in vrows])))
        ar_l.append(float(np.nanmean(s_ar)))
        an_l.append(float(np.nanmean(s_an)))
        g_l.append(float(np.nanmean(s_g)))
    return signed_false_motion_over_gain(np.array(ar_l), np.array(g_l), a_light_noref_by_layout=np.array(an_l), n_boot=10000, seed=0)

e4_max_diff = 0.0
for ref in e4_ref["models"]:
    mk = ref["key"]
    o_st = _sum_m4(metas_o, data_dir / "exp4" / "meas_orbit", mk)
    e4_max_diff = max(
        e4_max_diff,
        abs(round(o_st["G"], 4) - ref["G"]),
        abs(round(o_st["A_ref_over_G_pct"], 2) - ref["orbit_poles_pct"]),
        abs(round(o_st["A_noref_over_G_pct"], 2) - ref["orbit_bare_pct"]),
    )
from scripts.build_final_results import build_exp4
e4_rebuilt, _ = build_exp4(res_dir, data_dir)
groups_match = e4_rebuilt["video_vs_single_frame"] == e4_ref["video_vs_single_frame"]
print("Exp 4 group means and paired layout intervals match:", groups_match)
ok4 = e4_max_diff <= 0.01 and groups_match
all_pass &= ok4
print(f"[{'PASS' if ok4 else 'FAIL'}] Exp 4 (H2 Moving light)     : max_abs_diff={e4_max_diff:.6f}")

# --- Exp 5 (H3): Shadow vs size across 4 worlds ---
e5_ref = json.loads((res_dir / "exp5_shadow_vs_size_final.json").read_text(encoding="utf-8"))
m5_root = data_dir / "exp5"
def _load_e5_tbl(tag, mkey):
    spec = MODEL_SPECS[mkey]
    is_m = spec.raw_output_type == "metric_depth"
    vk = "delta_range_raw_m" if is_m else "delta_range"
    linz = m5_root / "meas_linz" / tag
    raw = m5_root / "meas" / tag
    cln = m5_root / "meas_v0_clean" / tag
    use_cln = cln.is_dir() and any(cln.glob("E*_L*.json"))
    mdir = linz if ((not is_m) and spec.raw_output_type in ("depth", "affine_depth") and linz.is_dir() and any(linz.glob("E*_L*.json"))) else raw
    by_env = {e: [] for e in WORLD_ORDER}
    for fp in sorted(mdir.glob("E*_L*.json")):
        d = json.loads(fp.read_text(encoding="utf-8"))
        env = d["meta"]["env"]
        clips = dict(d["clips"])
        if use_cln and (cln / fp.name).exists():
            for ck, cv in json.loads((cln / fp.name).read_text(encoding="utf-8")).get("clips", {}).items():
                if cv.get("kind") != "cal_real" and float(cv.get("v", -1.0)) == 0.0:
                    clips[ck] = cv
        cal = [c[vk] for c in clips.values() if c["kind"] == "cal_real" and np.isfinite(c.get(vk, float("nan")))]
        if not cal:
            continue
        gv = float(np.mean(cal))
        if gv < 0.05:
            continue
        cells = {}
        for c in clips.values():
            if c["kind"] == "factorial" and np.isfinite(c.get(vk, float("nan"))):
                cells.setdefault((round(float(c["v"]), 2), round(float(c["lam"]), 2)), []).append(float(c[vk]))
        by_env[env].append({"env": env, "layout": int(d["meta"]["layout"]), "G": gv, "dz": {k: float(np.mean(vs)) / gv for k, vs in cells.items()}})
    return by_env
def _avg_seeds(tbls):
    if len(tbls) == 1:
        return tbls[0]
    merged = {e: [] for e in WORLD_ORDER}
    for env in WORLD_ORDER:
        by_li = {}
        for t in tbls:
            for r in t[env]:
                by_li.setdefault(r["layout"], []).append(r)
        for li in sorted(by_li):
            rows = by_li[li]
            keys = set.intersection(*(set(r["dz"].keys()) for r in rows))
            merged[env].append({"env": env, "layout": li, "G": float(np.mean([r["G"] for r in rows])), "dz": {k: float(np.mean([r["dz"][k] for r in rows])) for k in keys}})
    return merged

recs5 = []
for ref in e5_ref["models"]:
    mk = ref["model"]
    tags = [f"{mk}_s{s}" for s in (0, 1, 2) if (m5_root / "meas" / f"{mk}_s{s}").is_dir()] or [mk]
    an = analyze_exp5_world_heterogeneity(_avg_seeds([_load_e5_tbl(t, mk) for t in tags]), v_hi=1.0, lam_hi=1.0, n_boot=10000, n_perm=10000, seed_off=10)
    recs5.append({"model": mk, **an})
holm_across_models(recs5)
e5_map = {m["model"]: m for m in e5_ref["models"]}
e5_max_diff = 0.0
for r in recs5:
    ref = e5_map[r["model"]]
    for effect in ("bA", "bB", "bAB"):
        for prefix in ("holm_p_", "holm_sig_"):
            field = prefix + effect
            if r[field] != ref[field]:
                raise ValueError(f"{r['model']} {field} differs from published analysis")
        if r["pooled"][effect + "_ci"] != ref[effect + "_ci"]:
            raise ValueError(f"{r['model']} {effect} confidence interval differs")
    for k in ("b0", "bA", "bB", "bAB"):
        e5_max_diff = max(e5_max_diff, abs(round(r["pooled"][k], 4) - ref[k]))
    for w in WORLD_ORDER:
        e5_max_diff = max(e5_max_diff, abs(round(r["per_world"][w]["bA"], 4) - ref["by_world_bA"][w]))
ok5 = e5_max_diff <= 0.0005
all_pass &= ok5
print(f"[{'PASS' if ok5 else 'FAIL'}] Exp 5 (H3 Shadow vs size)   : max_abs_diff={e5_max_diff:.6f}")

assert all_pass, "One or more experiments failed reproduction parity"
PYEOF

"${ENV_PYTHON}" "${REPO_DIR}/scripts/reproduce_results.py" --results-dir "${REPO_DIR}/results" --csv-dir "${OUT_DIR}/csv"
"${ENV_PYTHON}" -m src.figures.make_all --results-dir "${REPO_DIR}/results" --out-dir "${OUT_DIR}/figures"
echo "=== ALL 5 EXPERIMENTS, CSV TABLES, AND FIGURES REPRODUCED ON CPU (PASS) ==="
