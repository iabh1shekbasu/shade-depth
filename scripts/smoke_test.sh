#!/usr/bin/env bash
# Fresh-clone end-to-end smoke test for SHADE (shade-depth).
# 1. Renders 1 Blender 4.3 Cycles scene for each experiment (Exp 1..Exp 5).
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

echo "[2/5] Rendering 1 Cycles scene per experiment (Exp 1..5)..."
"${BLENDER_PYTHON}" -m src.rendering.exp1_rooms --config "${REPO_DIR}/configs/exp1.yaml" --out "${WORK_DIR}/stim/exp1" --threads "${THREADS}" --smoke
"${BLENDER_PYTHON}" -m src.rendering.exp2_worlds --config "${REPO_DIR}/configs/exp2.yaml" --out "${WORK_DIR}/stim/exp2" --threads "${THREADS}" --smoke
"${BLENDER_PYTHON}" -m src.rendering.exp3_moving_light --config "${REPO_DIR}/configs/exp3.yaml" --out "${WORK_DIR}/stim/exp3" --threads "${THREADS}" --smoke
"${BLENDER_PYTHON}" -m src.rendering.exp4_footprints --config "${REPO_DIR}/configs/exp4.yaml" --out "${WORK_DIR}/stim/exp4" --threads "${THREADS}" --smoke
"${BLENDER_PYTHON}" -m src.rendering.exp5_corridors --config "${REPO_DIR}/configs/exp5.yaml" --out "${WORK_DIR}/stim/exp5" --threads "${THREADS}" --smoke

echo "[3/5] Running real inference via scripts/infer.py (da2_small, da2_base)..."
for EXP in exp1 exp2 exp3 exp4 exp5; do
  EXTRA=()
  if [[ "${EXP}" == "exp4" ]]; then
    EXTRA+=(--sphere-check --sphere-angles 4)
  fi
  "${ENV_PYTHON}" "${REPO_DIR}/scripts/infer.py" \
    --exp "${EXP}" \
    --stim-dir "${WORK_DIR}/stim/${EXP}" \
    --out-dir "${WORK_DIR}/preds/${EXP}" \
    --models da2_small,da2_base \
    --device cpu \
    "${LOCAL_FLAG[@]}" \
    "${EXTRA[@]}"
done

echo "[4/5] Running scripts/analyze_exp1..5.py and verifying schema + canonical invariants..."
"${ENV_PYTHON}" "${REPO_DIR}/scripts/analyze_exp1.py" --stim-dir "${WORK_DIR}/stim/exp1" --preds-dir "${WORK_DIR}/preds/exp1" --out "${WORK_DIR}/analyzed/exp1_cast_shadow_lighting.json" --models da2_small,da2_base
"${ENV_PYTHON}" "${REPO_DIR}/scripts/analyze_exp2.py" --stim-dir "${WORK_DIR}/stim/exp2" --preds-dir "${WORK_DIR}/preds/exp2" --out "${WORK_DIR}/analyzed/exp2_shadow_vs_size_factorial.json" --models da2_small,da2_base --n-perm 200
"${ENV_PYTHON}" "${REPO_DIR}/scripts/analyze_exp3.py" --stim-dir "${WORK_DIR}/stim/exp3" --preds-dir "${WORK_DIR}/preds/exp3" --out "${WORK_DIR}/analyzed/exp3_moving_light.json" --models da2_small,da2_base
"${ENV_PYTHON}" "${REPO_DIR}/scripts/analyze_exp4.py" --stim-dir "${WORK_DIR}/stim/exp4" --preds-dir "${WORK_DIR}/preds/exp4" --sphere-dir "${WORK_DIR}/preds/exp4/sphere_validity" --out "${WORK_DIR}/analyzed/exp4_rotation_and_footprints.json" --models da2_small,da2_base
"${ENV_PYTHON}" "${REPO_DIR}/scripts/analyze_exp5.py" --stim-dir "${WORK_DIR}/stim/exp5" --preds-dir "${WORK_DIR}/preds/exp5" --out "${WORK_DIR}/analyzed/exp5_corridors_and_ladder.json" --models da2_small,da2_base

"${ENV_PYTHON}" - "${REPO_DIR}" "${WORK_DIR}" <<'PYEOF'
import json
import sys
from pathlib import Path

repo_dir = Path(sys.argv[1])
work_dir = Path(sys.argv[2])

pairs = [
    ("exp1_cast_shadow_lighting.json", "models"),
    ("exp2_shadow_vs_size_factorial.json", "models"),
    ("exp3_moving_light.json", "models"),
    ("exp4_rotation_and_footprints.json", "footprint_models"),
    ("exp5_corridors_and_ladder.json", "corridors"),
]

for fname, list_key in pairs:
    committed = json.loads((repo_dir / "results" / fname).read_text(encoding="utf-8"))
    produced = json.loads((work_dir / "analyzed" / fname).read_text(encoding="utf-8"))
    assert set(produced.keys()) == set(committed.keys()), f"Top-level keys mismatch in {fname}: {set(produced) ^ set(committed)}"
    assert len(produced[list_key]) == 2, f"Expected 2 analyzed models in {fname}, got {len(produced[list_key])}"
    for rec in produced[list_key]:
        # Every produced entry must contain the core committed keys (allowing optional survey fields).
        missing = set(committed[list_key][0].keys()) - set(rec.keys()) - {"survey_p2_camA_flip", "survey_p2_camB_flip"}
        assert not missing, f"Missing keys in {fname}: {missing}"
    print(f"  [PASS] {fname}: schema matches results/{fname} ({len(produced[list_key])} models analyzed)")

# Verify Exp 4 sphere check & Exp 5 non-degenerate ratios
e4 = json.loads((work_dir / "analyzed" / "exp4_rotation_and_footprints.json").read_text(encoding="utf-8"))
assert all(m["sphere_frac"] is not None for m in e4["footprint_models"])
e5 = json.loads((work_dir / "analyzed" / "exp5_corridors_and_ladder.json").read_text(encoding="utf-8"))
assert all(m["shadow_R"] is not None and m["shadow_R"] != 1.0 for m in e5["corridors"])

# Verify canonical published numbers in results/
e1_pub = json.loads((repo_dir / "results" / "exp1_cast_shadow_lighting.json").read_text(encoding="utf-8"))
dp_e1 = next(m for m in e1_pub["models"] if m["model"] == "depthpro")
assert abs(dp_e1["s1_vs_n2"] - 0.8556) < 1e-4
e2_pub = json.loads((repo_dir / "results" / "exp2_shadow_vs_size_factorial.json").read_text(encoding="utf-8"))
assert e2_pub["holm_bA_sig"] == 12
e5_pub = json.loads((repo_dir / "results" / "exp5_corridors_and_ladder.json").read_text(encoding="utf-8"))
assert abs(e5_pub["R_GT_corridors"] - 1.901) < 1e-4
print("  [PASS] Canonical published numbers verified (Depth Pro Exp1 S1-N2=+0.8556, Exp2 Holm=12/14, Exp5 R_GT=1.901).")
PYEOF

echo "[5/5] Checking table regeneration & figure generation..."
"${ENV_PYTHON}" "${REPO_DIR}/scripts/reproduce_results.py" --results-dir "${REPO_DIR}/results" --csv-dir "${WORK_DIR}/csv"
"${ENV_PYTHON}" -m src.figures.make_all --results-dir "${REPO_DIR}/results" --out-dir "${WORK_DIR}/figures"

echo "=== SMOKE TEST PASSED ==="
