#!/usr/bin/env bash
# End-to-end Experiment 4 pipeline: render (pure + orbiting) -> infer -> analyse -> figure.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="${REPO_DIR}:${PYTHONPATH:-}"
BLENDER_PYTHON="${BLENDER_PYTHON:-python3}"
ENV_PYTHON="${ENV_PYTHON:-python3}"
DATA_ROOT="${DATA_ROOT:-${REPO_DIR}/data/exp4}"
PREDS_ROOT="${PREDS_ROOT:-${REPO_DIR}/outputs/exp4/preds}"
OUT_ROOT="${OUT_ROOT:-${REPO_DIR}/outputs/exp4}"
MODELS="${MODELS:-all}"
DEVICE="${DEVICE:-auto}"
if [[ -n "${BLENDER_X11_LIBS:-}" ]]; then
  export LD_LIBRARY_PATH="${BLENDER_X11_LIBS}:${LD_LIBRARY_PATH:-}"
fi
THREADS="${THREADS:-32}"

"${BLENDER_PYTHON}" -m src.rendering.exp4_moving_light --config "${REPO_DIR}/configs/exp4.yaml" --out "${DATA_ROOT}/pure" --mode pure_moving_shadow --threads "${THREADS}"
"${BLENDER_PYTHON}" -m src.rendering.exp4_moving_light --config "${REPO_DIR}/configs/exp4.yaml" --out "${DATA_ROOT}/orbiting" --mode orbiting_sun --threads "${THREADS}"
"${ENV_PYTHON}" "${REPO_DIR}/scripts/infer.py" --exp exp4 --config "${REPO_DIR}/configs/exp4.yaml" --stim-dir "${DATA_ROOT}/pure" --out-dir "${PREDS_ROOT}/pure" --models "${MODELS}" --device "${DEVICE}"
"${ENV_PYTHON}" "${REPO_DIR}/scripts/infer.py" --exp exp4 --config "${REPO_DIR}/configs/exp4.yaml" --stim-dir "${DATA_ROOT}/orbiting" --out-dir "${PREDS_ROOT}/orbiting" --models "${MODELS}" --device "${DEVICE}"
"${ENV_PYTHON}" "${REPO_DIR}/scripts/analyze_exp4.py" --stim-dir "${DATA_ROOT}/pure" --preds-dir "${PREDS_ROOT}/pure" --orbit-stim-dir "${DATA_ROOT}/orbiting" --orbit-preds-dir "${PREDS_ROOT}/orbiting" --out "${OUT_ROOT}/exp4_moving_light.json" --models "${MODELS}"
"${ENV_PYTHON}" -m src.figures.fig4_exp4_moving_light --results-dir "${OUT_ROOT}" --out "${OUT_ROOT}/fig4_exp4_moving_light.png"
