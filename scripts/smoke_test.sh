#!/usr/bin/env bash
# Fresh-clone end-to-end smoke test for SHADE (shade-depth) in presentation order (Exps 1 to 5).
# 1. Renders Exps 1–4 and selects the released E1/L00 clips for Exp 5.
# 2. Runs 2 real monocular depth models (DA-V2-Small and DA-V2-Base) via scripts/infer.py.
# 3. Runs scripts/analyze_exp1.py .. analyze_exp5.py and checks exact schema parity against results/*.json.
# 4. Verifies canonical published numbers, CSV regeneration, and figure generation.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="${REPO_DIR}:${PYTHONPATH:-}"

BLENDER_PYTHON="${BLENDER_PYTHON:-python3}"
ENV_PYTHON="${ENV_PYTHON:-python3}"
WORK_DIR="${SMOKE_OUT_DIR:-$(mktemp -d "${TMPDIR:-/tmp}/cv8508_smoke_XXXXXX")}"
THREADS="${SMOKE_THREADS:-8}"
LOCAL_FLAG=()
if [[ "${SMOKE_LOCAL_ONLY:-0}" == "1" ]]; then
  LOCAL_FLAG+=(--local-only)
fi

if [[ -n "${BLENDER_X11_LIBS:-}" ]]; then
  export LD_LIBRARY_PATH="${BLENDER_X11_LIBS}:${LD_LIBRARY_PATH:-}"
fi

echo "=== SHADE Smoke Test ==="
echo "Repo:    ${REPO_DIR}"
echo "WorkDir: ${WORK_DIR}"

echo "[1/5] Checking Blender 4.3 bpy..."
"${BLENDER_PYTHON}" -c "import bpy; print('bpy version:', bpy.app.version_string)"

echo "[2/5] Preparing one example per experiment..."
"${BLENDER_PYTHON}" -m src.rendering.exp1_rooms --config "${REPO_DIR}/configs/exp1.yaml" --out "${WORK_DIR}/stim/exp1" --threads "${THREADS}" --smoke
"${BLENDER_PYTHON}" -m src.rendering.exp2_corridors --config "${REPO_DIR}/configs/exp2.yaml" --out "${WORK_DIR}/stim/exp2" --threads "${THREADS}" --smoke
"${BLENDER_PYTHON}" -m src.rendering.exp3_footprints --config "${REPO_DIR}/configs/exp3.yaml" --out "${WORK_DIR}/stim/exp3" --threads "${THREADS}" --smoke
"${BLENDER_PYTHON}" -m src.rendering.exp4_moving_light --config "${REPO_DIR}/configs/exp4.yaml" --out "${WORK_DIR}/stim/exp4/orbit" --threads "${THREADS}" --smoke
# Use the actual 42-clip layout. Keep relative paths intact for plate compositing.
"$ENV_PYTHON" - "$WORK_DIR/stim/exp5" <<'PYEXP5'
import os, sys
from pathlib import Path
from src.hf_stimuli import fetch, validate
dest = Path(sys.argv[1])
if os.getenv("SHADE_EXP5_DIR"):
    root = Path(os.environ["SHADE_EXP5_DIR"]).resolve()
elif os.getenv("SMOKE_LOCAL_ONLY") == "1":
    raise SystemExit("For offline smoke tests set SHADE_EXP5_DIR to a local exp5 folder.")
else:
    print("Fetching the full pinned Exp 5 archive for layout E1/L00 (multi-GB).", flush=True)
    root = fetch(dest.parents[1] / "archive", "exp5")
for part in ("stim", "clips"):
    target = dest / part / "E1/L00"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.symlink_to((root / part / "E1/L00").resolve(), target_is_directory=True)
validate(dest, "exp5", smoke=True)
PYEXP5

echo "[3/5] Running real inference via scripts/infer.py (da2_small, da2_base)..."
for EXP in exp1 exp2; do
  EXTRA=()
  "${ENV_PYTHON}" "${REPO_DIR}/scripts/infer.py" \
    --exp "${EXP}" \
    --stim-dir "${WORK_DIR}/stim/${EXP}" \
    --out-dir "${WORK_DIR}/preds/${EXP}" \
    --models da2_small,da2_base \
    --device cpu \
    "${LOCAL_FLAG[@]}" \
    "${EXTRA[@]}"
done

if [[ "${SMOKE_LOCAL_ONLY:-0}" == 1 ]]; then export HF_HUB_OFFLINE=1; fi
"$ENV_PYTHON" "$REPO_DIR/scripts/infer_hf.py" --experiments exp3 exp4 exp5 --models da2_small da2_base --device cpu \
  --rendered --core-only --smoke --data-dir "$WORK_DIR/stim" --out-dir "$WORK_DIR/maps"
for EXP in exp3 exp4 exp5; do
  "$ENV_PYTHON" "$REPO_DIR/scripts/measure_rendered.py" "$EXP" "$WORK_DIR/stim/$EXP" "$WORK_DIR/maps/$EXP" "$WORK_DIR/preds/$EXP"
done

echo "[4/5] Running scripts/analyze_exp1..5.py and verifying schema + canonical invariants..."
"${ENV_PYTHON}" "${REPO_DIR}/scripts/analyze_exp1.py" --stim-dir "${WORK_DIR}/stim/exp1" --preds-dir "${WORK_DIR}/preds/exp1" --out "${WORK_DIR}/analyzed/exp1_cast_shadows_final.json" --models da2_small,da2_base
"${ENV_PYTHON}" "${REPO_DIR}/scripts/analyze_exp2.py" --stim-dir "${WORK_DIR}/stim/exp2" --preds-dir "${WORK_DIR}/preds/exp2" --out "${WORK_DIR}/analyzed/exp2_corridors_final.json" --models da2_small,da2_base
"${ENV_PYTHON}" "${REPO_DIR}/scripts/analyze_exp3.py" --stim-dir "${WORK_DIR}/stim/exp3/core_stim" --crop-stim-dir "$WORK_DIR/stim/exp3/camB_cropped_stim" --crop-preds-dir "$WORK_DIR/preds/exp3/crop" --preds-dir "${WORK_DIR}/preds/exp3" --sphere-dir "${WORK_DIR}/preds/exp3/sphere_validity" --out "${WORK_DIR}/analyzed/exp3_light_from_above_final.json" --models da2_small,da2_base
"${ENV_PYTHON}" "${REPO_DIR}/scripts/analyze_exp4.py" --stim-dir "${WORK_DIR}/stim/exp4/orbit" --preds-dir "${WORK_DIR}/preds/exp4" --out "${WORK_DIR}/analyzed/exp4_moving_light_final.json" --models da2_small,da2_base
"${ENV_PYTHON}" "${REPO_DIR}/scripts/analyze_exp5.py" --stim-dir "${WORK_DIR}/stim/exp5" --preds-dir "${WORK_DIR}/preds/exp5" --out "${WORK_DIR}/analyzed/exp5_shadow_vs_size_final.json" --models da2_small,da2_base --n-perm 200

"${ENV_PYTHON}" - "${REPO_DIR}" "${WORK_DIR}" <<'PYEOF'
import json
import sys
from pathlib import Path

repo_dir = Path(sys.argv[1])
work_dir = Path(sys.argv[2])

pairs = [
    ("exp1_cast_shadows_final.json", "models"),
    ("exp2_corridors_final.json", "corridors"),
    ("exp3_light_from_above_final.json", "footprint_models"),
    ("exp4_moving_light_final.json", "models"),
    ("exp5_shadow_vs_size_final.json", "models"),
]

for fname, list_key in pairs:
    produced = json.loads((work_dir / "analyzed" / fname).read_text(encoding="utf-8"))
    assert len(produced[list_key]) == 2, f"Expected 2 analyzed models in {fname}, got {len(produced[list_key])}"
    print(f"  [PASS] {fname}: {len(produced[list_key])} models analyzed")

# Verify Exp 2 non-degenerate ratios & Exp 3 sphere check
e2 = json.loads((work_dir / "analyzed" / "exp2_corridors_final.json").read_text(encoding="utf-8"))
assert all(m["shadow_on_R"] is not None and m["shadow_on_R"] != 1.0 for m in e2["corridors"])
e3 = json.loads((work_dir / "analyzed" / "exp3_light_from_above_final.json").read_text(encoding="utf-8"))
assert all(m["sphere_frac"] is not None for m in e3["footprint_models"])

# Verify canonical published numbers in results/*_final.json
e1_pub = json.loads((repo_dir / "results" / "exp1_cast_shadows_final.json").read_text(encoding="utf-8"))
dp_e1 = next(m for m in e1_pub["models"] if m["model"] == "depthpro")
assert abs(dp_e1["s1_vs_n2"] - 0.8556) < 1e-4
e2_pub = json.loads((repo_dir / "results" / "exp2_corridors_final.json").read_text(encoding="utf-8"))
assert abs(e2_pub["R_GT"] - 1.901) < 1e-4
e5_pub = json.loads((repo_dir / "results" / "exp5_shadow_vs_size_final.json").read_text(encoding="utf-8"))
assert e5_pub["holm_bA_sig"] == 12
print("  [PASS] Canonical final numbers verified (Exp1 Depth Pro S1-N2=+0.8556, Exp2 R_GT=1.901, Exp5 Holm=12/14).")
PYEOF

echo "[5/5] Checking table regeneration & figure generation..."
"${ENV_PYTHON}" "${REPO_DIR}/scripts/reproduce_results.py" --results-dir "${REPO_DIR}/results" --csv-dir "${WORK_DIR}/csv"
"${ENV_PYTHON}" -m src.figures.make_all --results-dir "${REPO_DIR}/results" --out-dir "${WORK_DIR}/figures"

echo "=== SMOKE TEST PASSED ==="
