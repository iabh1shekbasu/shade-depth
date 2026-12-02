#!/usr/bin/env bash
# End-to-end Experiment 4 pipeline: SUN397 download -> footprint renders -> analyse -> figures.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="${REPO_DIR}:${PYTHONPATH:-}"
BLENDER_PYTHON="${BLENDER_PYTHON:-python3}"
ENV_PYTHON="${ENV_PYTHON:-python3}"
DATA_ROOT="${DATA_ROOT:-${REPO_DIR}/data/exp4}"
SUN397_ROOT="${SUN397_ROOT:-${REPO_DIR}/data/sun397}"
OUT_ROOT="${OUT_ROOT:-${REPO_DIR}/outputs/exp4}"
if [[ -n "${BLENDER_X11_LIBS:-}" ]]; then
  export LD_LIBRARY_PATH="${BLENDER_X11_LIBS}:${LD_LIBRARY_PATH:-}"
fi
THREADS="${THREADS:-32}"

"${ENV_PYTHON}" "${REPO_DIR}/scripts/download_sun397.py" --out "${SUN397_ROOT}"
"${BLENDER_PYTHON}" -m src.rendering.exp4_footprints --config "${REPO_DIR}/configs/exp4.yaml" --out "${DATA_ROOT}/footprints" --threads "${THREADS}"
"${ENV_PYTHON}" "${REPO_DIR}/scripts/reproduce_results.py" --results-dir "${REPO_DIR}/results" --csv-dir "${REPO_DIR}/results/csv"
"${ENV_PYTHON}" -m src.figures.fig4_exp4_rotation_footprints --results-dir "${REPO_DIR}/results" --out "${OUT_ROOT}/fig4_exp4_rotation_footprints.png"
