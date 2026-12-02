#!/usr/bin/env bash
# Parameterized SLURM template for Experiment 4 equal-step (10,000 steps x 3 seeds) rotation fine-tuning.
#   sbatch --partition="${SLURM_GPU_PARTITION}" --gres=gpu:1 --array=0-8 scripts/slurm/finetune_exp4.sbatch
#SBATCH --job-name=cv8508-exp4-ft
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=12:00:00
#SBATCH --output=logs/exp4_ft_%A_%a.out

set -euo pipefail

REPO_DIR="${REPO_DIR:-$(pwd)}"
ENV_PYTHON="${ENV_PYTHON:-python3}"
SUN397_ROOT="${SUN397_ROOT:-${REPO_DIR}/data/sun397}"
OUT_ROOT="${OUT_ROOT:-${REPO_DIR}/outputs/exp4_finetune}"
STEPS="${STEPS:-10000}"

MODELS=(da2_small da2_base da2_large)
SEEDS=(0 1 2)
TASK_ID="${SLURM_ARRAY_TASK_ID:-0}"
MODEL="${MODELS[$((TASK_ID / 3))]}"
SEED="${SEEDS[$((TASK_ID % 3))]}"

export PYTHONPATH="${REPO_DIR}:${PYTHONPATH:-}"
mkdir -p "${REPO_DIR}/logs" "${OUT_ROOT}"

echo "Exp 4 equal-step rotation fine-tune: model=${MODEL} steps=${STEPS} seed=${SEED}"
"${ENV_PYTHON}" "${REPO_DIR}/scripts/download_sun397.py" --out "${SUN397_ROOT}" --dry-run
echo "Configure training loop via configs/exp4.yaml (batch=16, lr_backbone=1e-5, lr_head=1e-4, train=6141, heldout=400)."
