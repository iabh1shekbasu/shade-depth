#!/usr/bin/env bash
# End-to-end Experiment 3 pipeline: render (pure + orbiting) -> analyse -> figures.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="${REPO_DIR}:${PYTHONPATH:-}"
BLENDER_PYTHON="${BLENDER_PYTHON:-python3}"
ENV_PYTHON="${ENV_PYTHON:-python3}"
DATA_ROOT="${DATA_ROOT:-${REPO_DIR}/data/exp3}"
OUT_ROOT="${OUT_ROOT:-${REPO_DIR}/outputs/exp3}"
if [[ -n "${BLENDER_X11_LIBS:-}" ]]; then
  export LD_LIBRARY_PATH="${BLENDER_X11_LIBS}:${LD_LIBRARY_PATH:-}"
fi
THREADS="${THREADS:-32}"

"${BLENDER_PYTHON}" -m src.rendering.exp3_moving_light --config "${REPO_DIR}/configs/exp3.yaml" --out "${DATA_ROOT}/pure" --mode pure_moving_shadow --threads "${THREADS}"
"${BLENDER_PYTHON}" -m src.rendering.exp3_moving_light --config "${REPO_DIR}/configs/exp3.yaml" --out "${DATA_ROOT}/orbiting" --mode orbiting_sun --threads "${THREADS}"
"${ENV_PYTHON}" "${REPO_DIR}/scripts/reproduce_results.py" --results-dir "${REPO_DIR}/results" --csv-dir "${REPO_DIR}/results/csv"
"${ENV_PYTHON}" -m src.figures.fig3_exp3_moving_light --results-dir "${REPO_DIR}/results" --out "${OUT_ROOT}/fig3_exp3_moving_light.png"
