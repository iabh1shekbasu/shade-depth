#!/usr/bin/env bash
# End-to-end Experiment 5 pipeline: corridor renders -> infer -> analyse -> figure.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="${REPO_DIR}:${PYTHONPATH:-}"
BLENDER_PYTHON="${BLENDER_PYTHON:-python3}"
ENV_PYTHON="${ENV_PYTHON:-python3}"
DATA_ROOT="${DATA_ROOT:-${REPO_DIR}/data/exp5}"
PREDS_ROOT="${PREDS_ROOT:-${REPO_DIR}/outputs/exp5/preds}"
OUT_ROOT="${OUT_ROOT:-${REPO_DIR}/outputs/exp5}"
MODELS="${MODELS:-all}"
DEVICE="${DEVICE:-auto}"
if [[ -n "${BLENDER_X11_LIBS:-}" ]]; then
  export LD_LIBRARY_PATH="${BLENDER_X11_LIBS}:${LD_LIBRARY_PATH:-}"
fi
THREADS="${THREADS:-24}"

"${BLENDER_PYTHON}" -m src.rendering.exp5_corridors --config "${REPO_DIR}/configs/exp5.yaml" --out "${DATA_ROOT}" --threads "${THREADS}"
"${ENV_PYTHON}" "${REPO_DIR}/scripts/infer.py" --exp exp5 --config "${REPO_DIR}/configs/exp5.yaml" --stim-dir "${DATA_ROOT}" --out-dir "${PREDS_ROOT}" --models "${MODELS}" --device "${DEVICE}"
"${ENV_PYTHON}" "${REPO_DIR}/scripts/analyze_exp5.py" --stim-dir "${DATA_ROOT}" --preds-dir "${PREDS_ROOT}" --out "${OUT_ROOT}/exp5_corridors_and_ladder.json" --models "${MODELS}"
"${ENV_PYTHON}" -m src.figures.fig5_exp5_corridors_ladder --results-dir "${OUT_ROOT}" --out "${OUT_ROOT}/fig5_exp5_corridors_ladder.png"
