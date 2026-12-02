#!/usr/bin/env bash
# Fresh-clone end-to-end smoke test for CV8508 perceptual-priors repository.
# 1. Renders 1 Blender 4.3 Cycles scene for each experiment (Exp 1..Exp 5).
# 2. Runs 2 real monocular depth models (DA-V2-Small and DA-V2-Base) on all 5 scenes.
# 3. Verifies output shapes, finiteness, measurement readouts, and canonical published numbers.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="${REPO_DIR}:${PYTHONPATH:-}"

BLENDER_PYTHON="${BLENDER_PYTHON:-python3}"
ENV_PYTHON="${ENV_PYTHON:-python3}"
WORK_DIR="${SMOKE_OUT_DIR:-$(mktemp -d "${TMPDIR:-/tmp}/cv8508_smoke_XXXXXX")}"
THREADS="${SMOKE_THREADS:-8}"

if [[ -n "${BLENDER_X11_LIBS:-}" ]]; then
  export LD_LIBRARY_PATH="${BLENDER_X11_LIBS}:${LD_LIBRARY_PATH:-}"
fi

echo "=== CV8508 Smoke Test ==="
echo "Repo:    ${REPO_DIR}"
echo "WorkDir: ${WORK_DIR}"

echo "[1/4] Checking Blender 4.3 bpy..."
"${BLENDER_PYTHON}" -c "import bpy; print('bpy version:', bpy.app.version_string)"

echo "[2/4] Rendering 1 Cycles scene per experiment (Exp 1..5)..."
"${BLENDER_PYTHON}" -m src.rendering.exp1_rooms --config "${REPO_DIR}/configs/exp1.yaml" --out "${WORK_DIR}/exp1" --threads "${THREADS}" --smoke
"${BLENDER_PYTHON}" -m src.rendering.exp2_worlds --config "${REPO_DIR}/configs/exp2.yaml" --out "${WORK_DIR}/exp2" --threads "${THREADS}" --smoke
"${BLENDER_PYTHON}" -m src.rendering.exp3_moving_light --config "${REPO_DIR}/configs/exp3.yaml" --out "${WORK_DIR}/exp3" --threads "${THREADS}" --smoke
"${BLENDER_PYTHON}" -m src.rendering.exp4_footprints --config "${REPO_DIR}/configs/exp4.yaml" --out "${WORK_DIR}/exp4" --threads "${THREADS}" --smoke
"${BLENDER_PYTHON}" -m src.rendering.exp5_corridors --config "${REPO_DIR}/configs/exp5.yaml" --out "${WORK_DIR}/exp5" --threads "${THREADS}" --smoke

echo "[3/4] Running 2 real models (DA-V2-Small & DA-V2-Base) + measurement checks..."
"${ENV_PYTHON}" - "${REPO_DIR}" "${WORK_DIR}" <<'PYEOF'
import json
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from src.measure import (
    affine_align_to_gt,
    ball_depth_readout,
    corridor_depth_ratio,
    depth_relief_curvature,
    false_motion_ratio_pct,
)
from src.models import load_model

repo_dir = Path(sys.argv[1])
work_dir = Path(sys.argv[2])
local_only = os.environ.get("SMOKE_LOCAL_ONLY", "0") == "1"

models = [
    load_model("da2_small", device="cpu", local_files_only=local_only),
    load_model("da2_base", device="cpu", local_files_only=local_only),
]

for wrapper in models:
    key = wrapper.spec.key
    raw_type = wrapper.raw_output_type
    assert raw_type == "disparity"

    # Exp 1: S1 vs N2 ball depth readout
    for cond in ("S1", "N2"):
        stem = work_dir / "exp1" / f"room00_{cond}_h0_s0"
        img = Image.open(f"{stem}.png")
        pred = wrapper.predict(img)
        gt = np.load(f"{stem}_gt_depth.npy")
        masks = np.load(f"{stem}_masks.npz")
        assert pred.shape == gt.shape and np.all(np.isfinite(pred)), f"{key} Exp1 bad shape/NaN"
        z_ball = ball_depth_readout(pred, gt, masks["ball"], masks["bg"], raw_type)
        assert np.isfinite(z_ball) and z_ball > 0.0

    # Exp 2: 2 clips (v=0.0, v=1.0)
    clip_dirs = sorted(p for p in (work_dir / "exp2").iterdir() if p.is_dir() and not p.name.startswith("_"))
    assert len(clip_dirs) >= 2
    img2 = Image.open(clip_dirs[0] / "frame_000.png")
    pred2 = wrapper.predict(img2)
    gt2 = np.load(clip_dirs[0] / "frame_000_gt_depth.npy")
    assert pred2.shape == gt2.shape and np.all(np.isfinite(pred2))

    # Exp 3: 4-frame stationary ball clip -> false motion ratio
    clip3 = next(p for p in (work_dir / "exp3").iterdir() if p.is_dir() and not p.name.startswith("_"))
    z_seq = []
    for fi in range(4):
        img3 = Image.open(clip3 / f"frame_{fi:03d}.png")
        pred3 = wrapper.predict(img3)
        gt3 = np.load(clip3 / f"frame_{fi:03d}_gt_depth.npy")
        m3 = np.load(clip3 / f"frame_{fi:03d}_masks.npz")
        assert pred3.shape == gt3.shape and np.all(np.isfinite(pred3))
        z_seq.append(ball_depth_readout(pred3, gt3, m3["ball"], m3["bg"], raw_type))
    e3_stat = false_motion_ratio_pct(np.array([z_seq]), gt_ref_motion_amplitude=0.8)
    assert np.isfinite(e3_stat["false_motion_pct"])

    # Exp 4: Cam A nadir + Cam B oblique + cropped Cam B relief curvature
    stem4 = work_dir / "exp4" / "sand_footprint_dent_camA_nadir_az000"
    img4 = Image.open(f"{stem4}.png")
    pred4 = wrapper.predict(img4)
    gt4 = np.load(f"{stem4}_gt_depth.npy")
    m4 = np.load(f"{stem4}_masks.npz")
    assert pred4.shape == gt4.shape and np.all(np.isfinite(pred4))
    aligned4, _, _ = affine_align_to_gt(pred4, gt4, m4["ring"], raw_type)
    curv4 = depth_relief_curvature(aligned4, m4["inner"], m4["ring"])
    assert np.isfinite(curv4)
    crop_path = work_dir / "exp4" / "sand_footprint_dent_camB_oblique_az000_crop.png"
    assert crop_path.exists()

    # Exp 5: calibrated corridor depth ratio R = Z_far / Z_near
    stem5 = work_dir / "exp5" / "corridor00_shadow"
    img5 = Image.open(f"{stem5}.png")
    pred5 = wrapper.predict(img5)
    gt5 = np.load(f"{stem5}_gt_depth.npy")
    m5 = np.load(f"{stem5}_masks.npz")
    assert pred5.shape == gt5.shape and np.all(np.isfinite(pred5))
    bg5 = (~m5["near"]) & (~m5["far"]) & np.isfinite(gt5)
    aligned5, _, _ = affine_align_to_gt(pred5, gt5, bg5, raw_type)
    ratio5 = corridor_depth_ratio(aligned5, m5["near"], m5["far"])
    assert np.isfinite(ratio5) and ratio5 > 0.0
    print(f"  [PASS] {key}: all 5 experiments inferred & measured (Exp3={e3_stat['false_motion_pct']:.1f}%, Exp5 R={ratio5:.3f})")

# Verify known published canonical numbers in results/
e1_pub = json.loads((repo_dir / "results" / "exp1_cast_shadow_lighting.json").read_text(encoding="utf-8"))
dp_e1 = next(m for m in e1_pub["models"] if m["model"] == "depthpro")
assert abs(dp_e1["s1_vs_n2"] - 0.8556) < 1e-4, f"Unexpected Depth Pro Exp 1 pull: {dp_e1['s1_vs_n2']}"
e2_pub = json.loads((repo_dir / "results" / "exp2_shadow_vs_size_factorial.json").read_text(encoding="utf-8"))
assert e2_pub["holm_bA_sig"] == 12
e5_pub = json.loads((repo_dir / "results" / "exp5_corridors_and_ladder.json").read_text(encoding="utf-8"))
assert abs(e5_pub["R_GT_corridors"] - 1.901) < 1e-4
print("  [PASS] Canonical published numbers verified (Depth Pro Exp1 S1-N2=+0.8556, Exp2 Holm=12/14, Exp5 R_GT=1.901).")
PYEOF

echo "[4/4] Checking results reproduction & figure generation..."
"${ENV_PYTHON}" "${REPO_DIR}/scripts/reproduce_results.py" --results-dir "${REPO_DIR}/results" --csv-dir "${WORK_DIR}/csv"
"${ENV_PYTHON}" -m src.figures.make_all --results-dir "${REPO_DIR}/results" --out-dir "${WORK_DIR}/figures"

echo "=== SMOKE TEST PASSED ==="
