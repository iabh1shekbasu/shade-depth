#!/usr/bin/env bash
# End-to-end Experiment 5 pipeline: corridor renders -> analyse -> figures.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="${REPO_DIR}:${PYTHONPATH:-}"
BLENDER_PYTHON="${BLENDER_PYTHON:-python3}"
ENV_PYTHON="${ENV_PYTHON:-python3}"
DATA_ROOT="${DATA_ROOT:-${REPO_DIR}/data/exp5}"
OUT_ROOT="${OUT_ROOT:-${REPO_DIR}/outputs/exp5}"
if [[ -n "${BLENDER_X11_LIBS:-}" ]]; then
  export LD_LIBRARY_PATH="${BLENDER_X11_LIBS}:${LD_LIBRARY_PATH:-}"
fi
THREADS="${THREADS:-24}"

"${BLENDER_PYTHON}" -m src.rendering.exp5_corridors --config "${REPO_DIR}/configs/exp5.yaml" --out "${DATA_ROOT}" --threads "${THREADS}"
"${ENV_PYTHON}" "${REPO_DIR}/scripts/reproduce_results.py" --results-dir "${REPO_DIR}/results" --csv-dir "${REPO_DIR}/results/csv"
"${ENV_PYTHON}" -m src.figures.fig5_exp5_corridors_ladder --results-dir "${REPO_DIR}/results" --out "${OUT_ROOT}/fig5_exp5_corridors_ladder.png"
