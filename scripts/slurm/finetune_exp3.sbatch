#!/usr/bin/env bash
# Parameterized SLURM template for Experiment 3 equal-step (10,000 steps x 3 seeds) rotation fine-tuning.
#   sbatch --partition="${SLURM_GPU_PARTITION}" --gres=gpu:1 --array=0-8 scripts/slurm/finetune_exp3.sbatch
#SBATCH --job-name=cv8508-exp3-ft
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=12:00:00
#SBATCH --output=logs/exp3_ft_%A_%a.out

set -euo pipefail

REPO_DIR="${REPO_DIR:-$(pwd)}"
ENV_PYTHON="${ENV_PYTHON:-python3}"
SUN397_ROOT="${SUN397_ROOT:-${REPO_DIR}/data/sun397}"
OUT_ROOT="${OUT_ROOT:-${REPO_DIR}/outputs/exp3_finetune}"
STEPS="${STEPS:-10000}"
BATCH="${BATCH:-16}"
LR_BACKBONE="${LR_BACKBONE:-1e-5}"
LR_HEAD="${LR_HEAD:-1e-4}"

MODELS=(da2_small da2_base da2_large)
SEEDS=(0 1 2)
TASK_ID="${SLURM_ARRAY_TASK_ID:-0}"
MODEL="${MODELS[$((TASK_ID / 3))]}"
SEED="${SEEDS[$((TASK_ID % 3))]}"

export PYTHONPATH="${REPO_DIR}:${PYTHONPATH:-}"
mkdir -p "${REPO_DIR}/logs" "${OUT_ROOT}/${MODEL}_s${SEED}"

"${ENV_PYTHON}" "${REPO_DIR}/scripts/finetune_exp3.py" \
  --model "${MODEL}" \
  --sun397-dir "${SUN397_ROOT}" \
  --out-dir "${OUT_ROOT}/${MODEL}_s${SEED}" \
  --steps "${STEPS}" \
  --batch "${BATCH}" \
  --lr-backbone "${LR_BACKBONE}" \
  --lr-head "${LR_HEAD}" \
  --seed "${SEED}" \
  --device cuda
