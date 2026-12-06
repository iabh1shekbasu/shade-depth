#!/usr/bin/env bash
# Render, infer and score the evaluated Experiment 3 design.
# For equal-step 10,000-step rotation fine-tuning, run scripts/finetune_exp3.py (or scripts/slurm/finetune_exp3.sbatch).
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="${REPO_DIR}:${PYTHONPATH:-}"
BLENDER_PYTHON="${BLENDER_PYTHON:-python3}"
ENV_PYTHON="${ENV_PYTHON:-python3}"
DATA_ROOT="${DATA_ROOT:-${REPO_DIR}/data/rendered}"
PREDS_ROOT="${PREDS_ROOT:-${REPO_DIR}/outputs/exp3/preds}"
OUT_ROOT="${OUT_ROOT:-${REPO_DIR}/outputs/exp3}"
MODELS="${MODELS:-all}"
DEVICE="${DEVICE:-auto}"
if [[ -n "${BLENDER_X11_LIBS:-}" ]]; then
  export LD_LIBRARY_PATH="${BLENDER_X11_LIBS}:${LD_LIBRARY_PATH:-}"
fi
THREADS="${THREADS:-8}"
EXPERIMENT=exp3
STIM="$DATA_ROOT/$EXPERIMENT"
MEAS="$OUT_ROOT/measurements"
EXTRA=()
SCORE=()
MODELS_ARGS=()
if [[ "$MODELS" != all ]]; then
  IFS=, read -ra keys <<< "$MODELS"
  MODELS_ARGS=(--models "${keys[@]}")
fi
render() {
  "$BLENDER_PYTHON" -m src.rendering.exp3_footprints --config "$REPO_DIR/configs/$EXPERIMENT.yaml" --threads "$THREADS" "$@"
}
if [[ "${SKIP_RENDER:-0}" != 1 ]]; then
  render --out "$STIM"
fi
if [[ "${CORE_ONLY:-0}" == 1 ]]; then
  EXTRA+=(--core-only)
else
  if [[ "${SKIP_RENDER:-0}" != 1 ]]; then render --mode full --out "$DATA_ROOT/sweep"; fi
  SCORE+=(--sweep)
fi
"$ENV_PYTHON" "$REPO_DIR/scripts/infer_hf.py" --rendered --data-dir "$DATA_ROOT" --experiments "$EXPERIMENT" \
  --out-dir "$PREDS_ROOT" --device "$DEVICE" "${MODELS_ARGS[@]}" "${EXTRA[@]}"
"$ENV_PYTHON" "$REPO_DIR/scripts/measure_rendered.py" "$EXPERIMENT" "$STIM" "$PREDS_ROOT/$EXPERIMENT" "$MEAS" "${SCORE[@]}"
ANALYSIS=()
if [[ "${CORE_ONLY:-0}" != 1 ]]; then ANALYSIS+=(--full-meas-dir "$MEAS/sweep"); fi
"$ENV_PYTHON" "$REPO_DIR/scripts/analyze_exp3.py" --stim-dir "$STIM/core_stim" --crop-stim-dir "$STIM/camB_cropped_stim" --crop-preds-dir "$MEAS/crop" --sphere-dir "$MEAS/sphere_validity" "${ANALYSIS[@]}" --preds-dir "$MEAS" --models "$MODELS" --out "$OUT_ROOT/exp3_light_from_above_final.json"
"${ENV_PYTHON}" -m src.figures.fig3_exp3_light_from_above --results-dir "${OUT_ROOT}" --out "${OUT_ROOT}/fig3_exp3_light_from_above.png"
