#!/usr/bin/env bash
# Level (a) CPU-only reproduction of SHADE main results (Exps 1 to 5 in presentation order).
# No GPU and no Blender required: recomputes every experiment from packaged per-unit measurements
# (shade_eval_bundle_v1.tar.gz unpacked to DATA_DIR or SHADE_DATA_DIR), regenerates all CSV tables
# and 5 paper figures, diffs against results/*.json, and prints PASS or FAIL per experiment.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="${REPO_DIR}:${PYTHONPATH:-}"
ENV_PYTHON="${ENV_PYTHON:-python3}"
DATA_DIR="${SHADE_DATA_DIR:-${REPO_DIR}/data}"
OUT_DIR="${REPRO_OUT_DIR:-$(mktemp -d "${TMPDIR:-/tmp}/shade_repro_main_XXXXXX")}"

if [[ ! -d "${DATA_DIR}/exp1" ]]; then
  echo "ERROR: Packaged evaluation data not found under DATA_DIR=${DATA_DIR}" >&2
  echo "Unpack shade_eval_bundle_v1.tar.gz into data/ or set SHADE_DATA_DIR=/path/to/unpacked_bundle." >&2
  exit 1
fi

echo "=== SHADE Main Results CPU Reproduction (Exps 1 to 5) ==="
echo "Repo:    ${REPO_DIR}"
echo "DataDir: ${DATA_DIR}"
echo "OutDir:  ${OUT_DIR}"

"${ENV_PYTHON}" - "${REPO_DIR}" "${DATA_DIR}" "${OUT_DIR}" <<'PYEOF'
import json
import sys
from pathlib import Path
import numpy as np

repo = Path(sys.argv[1])
data_dir = Path(sys.argv[2])
out_dir = Path(sys.argv[3])
out_dir.mkdir(parents=True, exist_ok=True)
res_dir = repo / "results"

from src.measure.exp1_metrics import fit_2pred_shadow, fit_ws_slope
from src.measure.exp2_metrics import ladder_geometric_pct
from src.measure.exp3_metrics import compute_flip180_rate, compute_shift180_deg, fit_cosine_tuning
from src.measure.exp4_metrics import exp4_per_version_metrics, signed_false_motion_over_gain
from src.measure.exp5_metrics import WORLD_ORDER, analyze_exp5_world_heterogeneity, holm_across_models
from src.models.registry import MODEL_SPECS
from src.stats.bootstrap import bootstrap_ci

all_pass = True

# --- Exp 1 (H1): Cast shadows ---
e1_ref = json.loads((res_dir / "exp1_cast_shadow_lighting.json").read_text(encoding="utf-8"))
b1 = json.loads((data_dir / "exp1" / "per_room_readouts.json").read_text(encoding="utf-8"))
fl = np.zeros((5, 5), dtype=bool)
fl[:, 1:] = True
e1_max_diff = 0.0
for ref in e1_ref["models"]:
    mk = ref["model"]
    r_ws, r_n2, r_n2_2p, r_L = [], [], [], []
    for rrec in b1["rooms"]:
        h_grid = np.repeat(np.array(rrec["h_floor"], dtype=np.float64)[:, None], 5, axis=1)
        s_s1 = np.array(rrec["s_s1"], dtype=np.float64)
        x_s1 = s_s1 - h_grid
        mdata = rrec["models"][mk]
        z_src = mdata["z_aligned"] if "z_aligned" in mdata else mdata
        z_s1 = np.array(z_src["S1"], dtype=np.float64)
        z_n2 = np.array(z_src["N2"], dtype=np.float64)
        z_L = np.array(z_src["L"], dtype=np.float64)
        r_ws.append(fit_ws_slope(x_s1[fl], (z_s1 - z_n2)[fl])[0])
        r_n2.append(fit_ws_slope(x_s1[fl], (z_n2 - h_grid)[fl])[0])
        r_n2_2p.append(fit_2pred_shadow(z_n2[fl], h_grid[fl], s_s1[fl])[1])
        r_L.append(fit_ws_slope(x_s1[fl], (z_L - z_n2)[fl])[0])
    ws_m, _, _ = bootstrap_ci(np.array(r_ws), np.mean, n_resamples=10000, seed=101)
    n2_m, _, _ = bootstrap_ci(np.array(r_n2), np.mean, n_resamples=10000, seed=102)
    n2_2p_m, _, _ = bootstrap_ci(np.array(r_n2_2p), np.mean, n_resamples=10000, seed=202)
    L_m = float(np.mean(r_L))
    e1_max_diff = max(
        e1_max_diff,
        abs(round(ws_m, 4) - ref["s1_vs_n2"]),
        abs(round(n2_m, 4) - ref["n2_slope_1d"]),
        abs(round(n2_2p_m, 4) - ref["n2_slope_2p"]),
        abs(round(L_m, 4) - ref["L_bright"]),
    )
ok1 = e1_max_diff <= 0.0005
all_pass &= ok1
print(f"[{'PASS' if ok1 else 'FAIL'}] Exp 1 (H1 Cast shadows)     : max_abs_diff={e1_max_diff:.6f}")

# --- Exp 2 (H1): Corridors and 6-stage ladder ---
e2_ref = json.loads((res_dir / "exp2_corridors_and_ladder.json").read_text(encoding="utf-8"))
b2 = json.loads((data_dir / "exp2" / "corridors_and_ladder_meas.json").read_text(encoding="utf-8"))
e2_max_diff = 0.0
for ref in e2_ref["corridors"]:
    mk = ref["model"]
    rows = b2["corridors_per_model"][mk]["rows"]
    m_no = round(float(np.mean([float(r["R_noshadow"]) for r in rows])), 4)
    m_sh = round(float(np.mean([float(r["R_shadow"]) for r in rows])), 4)
    e2_max_diff = max(e2_max_diff, abs(m_no - ref["float_R"]), abs(m_sh - ref["shadow_R"]))
for mk, cond_map in b2["ladder_per_model"].items():
    for ck, vals in cond_map.items():
        if ck in e2_ref["ladder_pct"].get(mk, {}):
            got = round(ladder_geometric_pct(vals), 2)
            e2_max_diff = max(e2_max_diff, abs(got - float(e2_ref["ladder_pct"][mk][ck])))
ok2 = e2_max_diff <= 0.02
all_pass &= ok2
print(f"[{'PASS' if ok2 else 'FAIL'}] Exp 2 (H1 Corridors/ladder) : max_abs_diff={e2_max_diff:.6f}")

# --- Exp 3 (H2): Light from above (3a/3b) ---
e3_ref = json.loads((res_dir / "exp3_rotation_and_footprints.json").read_text(encoding="utf-8"))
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
        for cam_name, acc, bucket in [("camA_nadir", fla, "core"), ("camB_oblique", flb, "core"), ("camB_crop", flc, "crop")]:
            vals = []
            for tag_d in srec[bucket].get(mk, {}).values():
                for az in (0, 180):
                    k0 = f"{cam_name}__el35_az{az:03d}__rot000" if bucket == "core" else f"az{az:03d}_rot000"
                    k180 = f"{cam_name}__el35_az{az:03d}__rot180" if bucket == "core" else f"az{az:03d}_rot180"
                    v0, v180 = tag_d.get(k0), tag_d.get(k180)
                    if v0 is not None and v180 is not None and abs(v0) > 1e-7 and abs(v180) > 1e-7:
                        vals.append(float((v0 > 0) != (v180 > 0)))
            if vals:
                acc.append(float(np.mean(vals)))
    fa, _ = compute_flip180_rate(fla, n_boot=10000, seed=303)
    fb, _ = compute_flip180_rate(flb, n_boot=10000, seed=304)
    fc, _ = compute_flip180_rate(flc, n_boot=10000, seed=305)
    e3_max_diff = max(e3_max_diff, abs(round(fa, 4) - ref["camA_flip180"]), abs(round(fb, 4) - ref["camB_full_flip180"]), abs(round(fc, 4) - ref["camB_crop_flip180"]))
ok3 = e3_max_diff <= 0.02
all_pass &= ok3
print(f"[{'PASS' if ok3 else 'FAIL'}] Exp 3 (H2 Light from above) : max_abs_diff={e3_max_diff:.6f}")

# --- Exp 4 (H2): Moving light ---
e4_ref = json.loads((res_dir / "exp4_moving_light.json").read_text(encoding="utf-8"))
metas_p = {int(d.name[1:]): json.loads((d / "meta.json").read_text(encoding="utf-8")) for d in sorted((data_dir / "exp4" / "stim_pure").iterdir()) if d.is_dir() and d.name.startswith("L")}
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
    p_st = _sum_m4(metas_p, data_dir / "exp4" / "meas_pure", mk)
    o_st = _sum_m4(metas_o, data_dir / "exp4" / "meas_orbit", mk)
    e4_max_diff = max(
        e4_max_diff,
        abs(p_st["G"] - ref["G"]),
        abs(p_st["A_ref_over_G_pct"] - ref["pure_ref"]),
        abs(p_st["A_noref_over_G_pct"] - ref["pure_bare"]),
        abs(o_st["A_ref_over_G_pct"] - ref["orbit_ref"]),
    )
ok4 = e4_max_diff <= 0.05
all_pass &= ok4
print(f"[{'PASS' if ok4 else 'FAIL'}] Exp 4 (H2 Moving light)     : max_abs_diff={e4_max_diff:.6f}")

# --- Exp 5 (H3): Shadow vs size across 4 worlds ---
e5_ref = json.loads((res_dir / "exp5_shadow_vs_size_factorial.json").read_text(encoding="utf-8"))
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
    an = analyze_exp5_world_heterogeneity(_avg_seeds([_load_e5_tbl(t, mk) for t in tags]), v_hi=1.0, lam_hi=1.0, n_boot=10000, n_perm=10000, seed_off=0)
    recs5.append({"model": mk, **an})
holm_across_models(recs5)
e5_map = {m["model"]: m for m in e5_ref["models"]}
e5_max_diff = 0.0
for r in recs5:
    ref = e5_map[r["model"]]
    assert r["holm_sig_bA"] == ref["holm_sig_bA"]
    for k in ("b0", "bA", "bB", "bAB"):
        e5_max_diff = max(e5_max_diff, abs(round(r["pooled"][k], 4) - ref[k]))
    for w in WORLD_ORDER:
        e5_max_diff = max(e5_max_diff, abs(round(r["per_world"][w]["bA"], 4) - ref["by_world_bA"][w]))
ok5 = e5_max_diff <= 0.0005
all_pass &= ok5
print(f"[{'PASS' if ok5 else 'FAIL'}] Exp 5 (H3 Shadow vs size)   : max_abs_diff={e5_max_diff:.6f}")

assert all_pass, "One or more experiments failed reproduction parity!"
PYEOF

"${ENV_PYTHON}" "${REPO_DIR}/scripts/reproduce_results.py" --results-dir "${REPO_DIR}/results" --csv-dir "${OUT_DIR}/csv"
"${ENV_PYTHON}" -m src.figures.make_all --results-dir "${REPO_DIR}/results" --out-dir "${OUT_DIR}/figures"
echo "=== ALL 5 EXPERIMENTS, CSV TABLES, AND FIGURES REPRODUCED ON CPU (PASS) ==="
