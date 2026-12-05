#!/usr/bin/env bash
# End-to-end Experiment 2 pipeline: corridor renders -> infer -> analyse -> figure.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="${REPO_DIR}:${PYTHONPATH:-}"
BLENDER_PYTHON="${BLENDER_PYTHON:-python3}"
ENV_PYTHON="${ENV_PYTHON:-python3}"
DATA_ROOT="${DATA_ROOT:-${REPO_DIR}/data/exp2}"
PREDS_ROOT="${PREDS_ROOT:-${REPO_DIR}/outputs/exp2/preds}"
OUT_ROOT="${OUT_ROOT:-${REPO_DIR}/outputs/exp2}"
MODELS="${MODELS:-all}"
DEVICE="${DEVICE:-auto}"
if [[ -n "${BLENDER_X11_LIBS:-}" ]]; then
  export LD_LIBRARY_PATH="${BLENDER_X11_LIBS}:${LD_LIBRARY_PATH:-}"
fi
THREADS="${THREADS:-24}"

# Preserve the original released stimuli when present.
if ! compgen -G "$DATA_ROOT/*/gt_and_masks.npz" >/dev/null &&
   ! compgen -G "$DATA_ROOT/corridors_stim/*/gt_and_masks.npz" >/dev/null &&
   ! compgen -G "$DATA_ROOT/*_shadow_on_meta.json" >/dev/null; then
  "${BLENDER_PYTHON}" -m src.rendering.exp2_corridors --config "${REPO_DIR}/configs/exp2.yaml" --out "${DATA_ROOT}" --threads "${THREADS}"
fi
"${ENV_PYTHON}" "${REPO_DIR}/scripts/infer.py" --exp exp2 --config "${REPO_DIR}/configs/exp2.yaml" --stim-dir "${DATA_ROOT}" --out-dir "${PREDS_ROOT}" --models "${MODELS}" --device "${DEVICE}"
"${ENV_PYTHON}" "${REPO_DIR}/scripts/analyze_exp2.py" --stim-dir "${DATA_ROOT}" --preds-dir "${PREDS_ROOT}" --out "${OUT_ROOT}/exp2_corridors_final.json" --models "${MODELS}"
"${ENV_PYTHON}" -m src.figures.fig2_exp2_corridors --results-dir "${OUT_ROOT}" --out "${OUT_ROOT}/fig2_exp2_corridors.png"
