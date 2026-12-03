#!/usr/bin/env bash
# Parameterized SLURM template for GPU model inference and analysis (Exps 1 to 5).
# Shares the same DATA_ROOT and OUT_ROOT layout as scripts/slurm/render.sbatch:
#   sbatch --partition="${SLURM_GPU_PARTITION}" --gres=gpu:1 --export=ALL,EXP=exp1 scripts/slurm/infer.sbatch
#SBATCH --job-name=cv8508-infer
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=08:00:00
#SBATCH --output=logs/infer_%x_%j.out

set -euo pipefail

REPO_DIR="${REPO_DIR:-$(pwd)}"
ENV_PYTHON="${ENV_PYTHON:-python3}"
EXP="${EXP:-exp1}"
DATA_ROOT="${DATA_ROOT:-${REPO_DIR}/data}"
OUT_ROOT="${OUT_ROOT:-${REPO_DIR}/outputs}"
MODELS="${MODELS:-all}"
DEVICE="${DEVICE:-cuda}"

export PYTHONPATH="${REPO_DIR}:${PYTHONPATH:-}"
mkdir -p "${REPO_DIR}/logs" "${OUT_ROOT}/${EXP}/preds"

case "${EXP}" in
  exp1)
    STIM_DIR="${DATA_ROOT}/exp1"
    PREDS_DIR="${OUT_ROOT}/exp1/preds"
    OUT_JSON="${OUT_ROOT}/exp1/exp1_cast_shadow_lighting.json"
    "${ENV_PYTHON}" "${REPO_DIR}/scripts/infer.py" --exp exp1 --config "${REPO_DIR}/configs/exp1.yaml" --stim-dir "${STIM_DIR}" --out-dir "${PREDS_DIR}" --models "${MODELS}" --device "${DEVICE}"
    "${ENV_PYTHON}" "${REPO_DIR}/scripts/analyze_exp1.py" --stim-dir "${STIM_DIR}" --preds-dir "${PREDS_DIR}" --out "${OUT_JSON}" --models "${MODELS}"
    ;;
  exp2)
    STIM_DIR="${DATA_ROOT}/exp2"
    PREDS_DIR="${OUT_ROOT}/exp2/preds"
    OUT_JSON="${OUT_ROOT}/exp2/exp2_shadow_vs_size_factorial.json"
    "${ENV_PYTHON}" "${REPO_DIR}/scripts/infer.py" --exp exp2 --config "${REPO_DIR}/configs/exp2.yaml" --stim-dir "${STIM_DIR}" --out-dir "${PREDS_DIR}" --models "${MODELS}" --device "${DEVICE}"
    "${ENV_PYTHON}" "${REPO_DIR}/scripts/analyze_exp2.py" --stim-dir "${STIM_DIR}" --preds-dir "${PREDS_DIR}" --out "${OUT_JSON}" --models "${MODELS}"
    ;;
  exp3)
    PURE_STIM="${DATA_ROOT}/exp3/pure"
    ORBIT_STIM="${DATA_ROOT}/exp3/orbit"
    PURE_PREDS="${OUT_ROOT}/exp3/preds_pure"
    ORBIT_PREDS="${OUT_ROOT}/exp3/preds_orbit"
    OUT_JSON="${OUT_ROOT}/exp3/exp3_moving_light.json"
    "${ENV_PYTHON}" "${REPO_DIR}/scripts/infer.py" --exp exp3 --config "${REPO_DIR}/configs/exp3.yaml" --stim-dir "${PURE_STIM}" --out-dir "${PURE_PREDS}" --models "${MODELS}" --device "${DEVICE}"
    ORBIT_ARGS=()
    if [[ -d "${ORBIT_STIM}" ]]; then
      "${ENV_PYTHON}" "${REPO_DIR}/scripts/infer.py" --exp exp3 --config "${REPO_DIR}/configs/exp3.yaml" --stim-dir "${ORBIT_STIM}" --out-dir "${ORBIT_PREDS}" --models "${MODELS}" --device "${DEVICE}"
      ORBIT_ARGS=(--orbit-stim-dir "${ORBIT_STIM}" --orbit-preds-dir "${ORBIT_PREDS}")
    fi
    "${ENV_PYTHON}" "${REPO_DIR}/scripts/analyze_exp3.py" --stim-dir "${PURE_STIM}" --preds-dir "${PURE_PREDS}" "${ORBIT_ARGS[@]}" --out "${OUT_JSON}" --models "${MODELS}"
    ;;
  exp4)
    STIM_DIR="${DATA_ROOT}/exp4/footprints"
    PREDS_DIR="${OUT_ROOT}/exp4/preds"
    OUT_JSON="${OUT_ROOT}/exp4/exp4_rotation_and_footprints.json"
    "${ENV_PYTHON}" "${REPO_DIR}/scripts/infer.py" --exp exp4 --config "${REPO_DIR}/configs/exp4.yaml" --stim-dir "${STIM_DIR}" --out-dir "${PREDS_DIR}" --models "${MODELS}" --device "${DEVICE}" --sphere-check
    "${ENV_PYTHON}" "${REPO_DIR}/scripts/analyze_exp4.py" --stim-dir "${STIM_DIR}" --preds-dir "${PREDS_DIR}" --sphere-dir "${PREDS_DIR}/sphere_validity" --out "${OUT_JSON}" --models "${MODELS}"
    ;;
  exp5)
    STIM_DIR="${DATA_ROOT}/exp5"
    PREDS_DIR="${OUT_ROOT}/exp5/preds"
    OUT_JSON="${OUT_ROOT}/exp5/exp5_corridors_and_ladder.json"
    "${ENV_PYTHON}" "${REPO_DIR}/scripts/infer.py" --exp exp5 --config "${REPO_DIR}/configs/exp5.yaml" --stim-dir "${STIM_DIR}" --out-dir "${PREDS_DIR}" --models "${MODELS}" --device "${DEVICE}"
    "${ENV_PYTHON}" "${REPO_DIR}/scripts/analyze_exp5.py" --stim-dir "${STIM_DIR}" --preds-dir "${PREDS_DIR}" --out "${OUT_JSON}" --models "${MODELS}"
    ;;
  *)
    echo "Unsupported EXP=${EXP}" >&2
    exit 1
    ;;
esac
