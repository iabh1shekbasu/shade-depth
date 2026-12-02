#!/usr/bin/env bash
# Parameterized SLURM template for GPU model inference and evaluation.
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

export PYTHONPATH="${REPO_DIR}:${PYTHONPATH:-}"
mkdir -p "${REPO_DIR}/logs"

bash "${REPO_DIR}/scripts/run_${EXP}.sh"
