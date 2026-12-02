#!/usr/bin/env bash
# Parameterized SLURM template for GPU model inference and analysis (Exps 1 to 5).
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
DATA_ROOT="${DATA_ROOT:-${REPO_DIR}/data/${EXP}}"
PREDS_ROOT="${PREDS_ROOT:-${REPO_DIR}/outputs/${EXP}/preds}"
OUT_ROOT="${OUT_ROOT:-${REPO_DIR}/outputs/${EXP}}"
MODELS="${MODELS:-all}"
DEVICE="${DEVICE:-cuda}"

export PYTHONPATH="${REPO_DIR}:${PYTHONPATH:-}"
mkdir -p "${REPO_DIR}/logs" "${PREDS_ROOT}" "${OUT_ROOT}"

EXTRA_ARGS=()
if [[ "${EXP}" == "exp4" ]]; then
  EXTRA_ARGS+=(--sphere-check)
fi

"${ENV_PYTHON}" "${REPO_DIR}/scripts/infer.py" \
  --exp "${EXP}" \
  --config "${REPO_DIR}/configs/${EXP}.yaml" \
  --stim-dir "${DATA_ROOT}" \
  --out-dir "${PREDS_ROOT}" \
  --models "${MODELS}" \
  --device "${DEVICE}" \
  "${EXTRA_ARGS[@]}"

"${ENV_PYTHON}" "${REPO_DIR}/scripts/analyze_${EXP}.py" \
  --stim-dir "${DATA_ROOT}" \
  --preds-dir "${PREDS_ROOT}" \
  --out "${OUT_ROOT}/${EXP}_results.json" \
  --models "${MODELS}"
