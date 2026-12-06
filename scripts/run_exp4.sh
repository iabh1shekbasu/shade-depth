#!/usr/bin/env bash
# Render, infer and score the evaluated Experiment 4 design.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="${REPO_DIR}:${PYTHONPATH:-}"
BLENDER_PYTHON="${BLENDER_PYTHON:-python3}"
ENV_PYTHON="${ENV_PYTHON:-python3}"
DATA_ROOT="${DATA_ROOT:-${REPO_DIR}/data/rendered}"
PREDS_ROOT="${PREDS_ROOT:-${REPO_DIR}/outputs/exp4/preds}"
OUT_ROOT="${OUT_ROOT:-${REPO_DIR}/outputs/exp4}"
MODELS="${MODELS:-all}"
DEVICE="${DEVICE:-auto}"
if [[ -n "${BLENDER_X11_LIBS:-}" ]]; then
  export LD_LIBRARY_PATH="${BLENDER_X11_LIBS}:${LD_LIBRARY_PATH:-}"
fi
THREADS="${THREADS:-8}"
EXPERIMENT=exp4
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
  "$BLENDER_PYTHON" -m src.rendering.exp4_moving_light --config "$REPO_DIR/configs/$EXPERIMENT.yaml" --threads "$THREADS" "$@"
}
if [[ "${SKIP_RENDER:-0}" != 1 ]]; then
  render --out "$STIM/orbit"
fi
"$ENV_PYTHON" "$REPO_DIR/scripts/infer_hf.py" --rendered --data-dir "$DATA_ROOT" --experiments "$EXPERIMENT" \
  --out-dir "$PREDS_ROOT" --device "$DEVICE" "${MODELS_ARGS[@]}" "${EXTRA[@]}"
"$ENV_PYTHON" "$REPO_DIR/scripts/measure_rendered.py" "$EXPERIMENT" "$STIM" "$PREDS_ROOT/$EXPERIMENT" "$MEAS" "${SCORE[@]}"
"$ENV_PYTHON" "$REPO_DIR/scripts/analyze_exp4.py" --stim-dir "$STIM/orbit" --preds-dir "$MEAS" --models "$MODELS" --out "$OUT_ROOT/exp4_moving_light_final.json"
"${ENV_PYTHON}" -m src.figures.fig4_exp4_moving_light --results-dir "${OUT_ROOT}" --out "${OUT_ROOT}/fig4_exp4_moving_light.png"
