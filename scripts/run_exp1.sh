#!/usr/bin/env bash
# End-to-end Experiment 1 pipeline: render -> infer -> analyse -> figure.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="${REPO_DIR}:${PYTHONPATH:-}"
BLENDER_PYTHON="${BLENDER_PYTHON:-python3}"
ENV_PYTHON="${ENV_PYTHON:-python3}"
DATA_ROOT="${DATA_ROOT:-${REPO_DIR}/data/exp1}"
PREDS_ROOT="${PREDS_ROOT:-${REPO_DIR}/outputs/exp1/preds}"
OUT_ROOT="${OUT_ROOT:-${REPO_DIR}/outputs/exp1}"
MODELS="${MODELS:-all}"
DEVICE="${DEVICE:-auto}"
if [[ -n "${BLENDER_X11_LIBS:-}" ]]; then
  export LD_LIBRARY_PATH="${BLENDER_X11_LIBS}:${LD_LIBRARY_PATH:-}"
fi
THREADS="${THREADS:-32}"

"${BLENDER_PYTHON}" -m src.rendering.exp1_rooms --config "${REPO_DIR}/configs/exp1.yaml" --out "${DATA_ROOT}" --threads "${THREADS}"
"${ENV_PYTHON}" "${REPO_DIR}/scripts/infer.py" --exp exp1 --config "${REPO_DIR}/configs/exp1.yaml" --stim-dir "${DATA_ROOT}" --out-dir "${PREDS_ROOT}" --models "${MODELS}" --device "${DEVICE}"
"${ENV_PYTHON}" "${REPO_DIR}/scripts/analyze_exp1.py" --stim-dir "${DATA_ROOT}" --preds-dir "${PREDS_ROOT}" --out "${OUT_ROOT}/exp1_cast_shadow_lighting.json" --models "${MODELS}"
"${ENV_PYTHON}" -m src.figures.fig1_exp1_cast_shadow --results-dir "${OUT_ROOT}" --out "${OUT_ROOT}/fig1_exp1_cast_shadow.png"
