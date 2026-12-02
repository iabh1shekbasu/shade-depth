#!/usr/bin/env bash
# End-to-end Experiment 1 pipeline: render -> infer -> analyse -> figures.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="${REPO_DIR}:${PYTHONPATH:-}"
BLENDER_PYTHON="${BLENDER_PYTHON:-python3}"
ENV_PYTHON="${ENV_PYTHON:-python3}"
DATA_ROOT="${DATA_ROOT:-${REPO_DIR}/data/exp1}"
OUT_ROOT="${OUT_ROOT:-${REPO_DIR}/outputs/exp1}"
if [[ -n "${BLENDER_X11_LIBS:-}" ]]; then
  export LD_LIBRARY_PATH="${BLENDER_X11_LIBS}:${LD_LIBRARY_PATH:-}"
fi
THREADS="${THREADS:-32}"

"${BLENDER_PYTHON}" -m src.rendering.exp1_rooms --config "${REPO_DIR}/configs/exp1.yaml" --out "${DATA_ROOT}" --threads "${THREADS}"
"${ENV_PYTHON}" "${REPO_DIR}/scripts/reproduce_results.py" --results-dir "${REPO_DIR}/results" --csv-dir "${REPO_DIR}/results/csv"
"${ENV_PYTHON}" -m src.figures.fig1_exp1_cast_shadow --results-dir "${REPO_DIR}/results" --out "${OUT_ROOT}/fig1_exp1_cast_shadow.png"
