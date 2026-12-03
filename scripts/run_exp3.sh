#!/usr/bin/env bash
# End-to-end Experiment 3 pipeline: SUN397 download -> footprint renders -> infer + sphere check -> analyse -> figure.
# For equal-step 10,000-step rotation fine-tuning, run scripts/finetune_exp3.py (or scripts/slurm/finetune_exp3.sbatch).
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="${REPO_DIR}:${PYTHONPATH:-}"
BLENDER_PYTHON="${BLENDER_PYTHON:-python3}"
ENV_PYTHON="${ENV_PYTHON:-python3}"
DATA_ROOT="${DATA_ROOT:-${REPO_DIR}/data/exp3}"
SUN397_ROOT="${SUN397_ROOT:-${REPO_DIR}/data/sun397}"
PREDS_ROOT="${PREDS_ROOT:-${REPO_DIR}/outputs/exp3/preds}"
OUT_ROOT="${OUT_ROOT:-${REPO_DIR}/outputs/exp3}"
MODELS="${MODELS:-all}"
DEVICE="${DEVICE:-auto}"
if [[ -n "${BLENDER_X11_LIBS:-}" ]]; then
  export LD_LIBRARY_PATH="${BLENDER_X11_LIBS}:${LD_LIBRARY_PATH:-}"
fi
THREADS="${THREADS:-32}"

"${ENV_PYTHON}" "${REPO_DIR}/scripts/download_sun397.py" --out "${SUN397_ROOT}"
"${BLENDER_PYTHON}" -m src.rendering.exp3_footprints --config "${REPO_DIR}/configs/exp3.yaml" --out "${DATA_ROOT}/footprints" --threads "${THREADS}"
"${ENV_PYTHON}" "${REPO_DIR}/scripts/infer.py" --exp exp3 --config "${REPO_DIR}/configs/exp3.yaml" --stim-dir "${DATA_ROOT}/footprints" --out-dir "${PREDS_ROOT}" --models "${MODELS}" --device "${DEVICE}" --sphere-check
"${ENV_PYTHON}" "${REPO_DIR}/scripts/analyze_exp3.py" --stim-dir "${DATA_ROOT}/footprints" --preds-dir "${PREDS_ROOT}" --sphere-dir "${PREDS_ROOT}/sphere_validity" --out "${OUT_ROOT}/exp3_rotation_and_footprints.json" --models "${MODELS}"
"${ENV_PYTHON}" -m src.figures.fig3_exp3_rotation_footprints --results-dir "${OUT_ROOT}" --out "${OUT_ROOT}/fig3_exp3_rotation_footprints.png"
