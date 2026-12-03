#!/usr/bin/env bash
# Parameterized SLURM template for Blender 4.3 Cycles CPU rendering.
# Override partition/account/resources via sbatch CLI flags or environment variables:
#   sbatch --partition="${SLURM_PARTITION}" --export=ALL,EXP=exp1 scripts/slurm/render.sbatch
#SBATCH --job-name=cv8508-render
#SBATCH --cpus-per-task=32
#SBATCH --mem=32G
#SBATCH --time=06:00:00
#SBATCH --output=logs/render_%x_%j.out

set -euo pipefail

REPO_DIR="${REPO_DIR:-$(pwd)}"
BLENDER_PYTHON="${BLENDER_PYTHON:-python3}"
DATA_ROOT="${DATA_ROOT:-${REPO_DIR}/data}"
EXP="${EXP:-exp1}"
THREADS="${SLURM_CPUS_PER_TASK:-32}"

export PYTHONPATH="${REPO_DIR}:${PYTHONPATH:-}"
if [[ -n "${BLENDER_X11_LIBS:-}" ]]; then
  export LD_LIBRARY_PATH="${BLENDER_X11_LIBS}:${LD_LIBRARY_PATH:-}"
fi

mkdir -p "${REPO_DIR}/logs" "${DATA_ROOT}/${EXP}"

case "${EXP}" in
  exp1) "${BLENDER_PYTHON}" -m src.rendering.exp1_rooms --config "${REPO_DIR}/configs/exp1.yaml" --out "${DATA_ROOT}/exp1" --threads "${THREADS}" ;;
  exp2) "${BLENDER_PYTHON}" -m src.rendering.exp2_worlds --config "${REPO_DIR}/configs/exp2.yaml" --out "${DATA_ROOT}/exp2" --threads "${THREADS}" ;;
  exp3)
    "${BLENDER_PYTHON}" -m src.rendering.exp3_moving_light --config "${REPO_DIR}/configs/exp3.yaml" --out "${DATA_ROOT}/exp3/pure" --mode pure_moving_shadow --threads "${THREADS}"
    "${BLENDER_PYTHON}" -m src.rendering.exp3_moving_light --config "${REPO_DIR}/configs/exp3.yaml" --out "${DATA_ROOT}/exp3/orbit" --mode orbiting_sun --threads "${THREADS}"
    ;;
  exp4) "${BLENDER_PYTHON}" -m src.rendering.exp4_footprints --config "${REPO_DIR}/configs/exp4.yaml" --out "${DATA_ROOT}/exp4/footprints" --threads "${THREADS}" ;;
  exp5) "${BLENDER_PYTHON}" -m src.rendering.exp5_corridors --config "${REPO_DIR}/configs/exp5.yaml" --out "${DATA_ROOT}/exp5" --threads "${THREADS}" ;;
  *) echo "Unsupported EXP=${EXP}" >&2; exit 1 ;;
esac
