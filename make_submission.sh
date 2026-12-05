#!/usr/bin/env bash
# Build the self-contained SHADE Dec 15 submission zip:
#   code + configs + canonical final results/CSVs + executed teaching notebooks/HTML +
#   per-unit evaluation bundle (+ natural stimuli in full mode) +
#   two-level README.md + placeholder paper.pdf + placeholder LLM_USAGE.md.
#
# Usage:
#   bash make_submission.sh [--lite | --full-exp5] [--out /path/to/archive.zip]
#
# Modes:
#   default       Full package: all natural stimuli for Exps 1 to 4 + Exp 5 4-world
#                 L00 demo clips/masks + complete 5-experiment evaluation bundle (~1.1 GB).
#   --lite        Lite package: code, configs, *_final.json results, CSVs, notebooks + HTML,
#                 complete 5-experiment per-unit evaluation bundle, README, placeholders;
#                 no stimulus images (~65 MB). Reproduces every reported number on CPU.
#   --full-exp5   Full package including all 52 Exp 5 layouts (2,184 clips, ~9.1 GB).
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_DIR="$(cd "${REPO_DIR}/.." && pwd)"
RELEASE_DIR="${SHADE_RELEASE_DIR:-${WORKSPACE_DIR}/shade_dataset_release}"
ARCHIVE_DIR="${SHADE_ARCHIVE_DIR:-${WORKSPACE_DIR}/shade_renders}"
ENV_PYTHON="${ENV_PYTHON:-${WORKSPACE_DIR}/notebooks/env/bin/python}"
if [[ ! -x "${ENV_PYTHON}" ]]; then
  ENV_PYTHON="$(command -v python3)"
fi

LITE_MODE=0
FULL_EXP5=0
OUT_ZIP=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --lite)
      LITE_MODE=1
      shift
      ;;
    --full-exp5)
      FULL_EXP5=1
      shift
      ;;
    --out)
      OUT_ZIP="$2"
      shift 2
      ;;
    -h|--help)
      sed -n '2,17p' "${BASH_SOURCE[0]}"
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 1
      ;;
  esac
done

if [[ "${LITE_MODE}" -eq 1 && "${FULL_EXP5}" -eq 1 ]]; then
  echo "ERROR: --lite and --full-exp5 are mutually exclusive." >&2
  exit 1
fi

if [[ -z "${OUT_ZIP}" ]]; then
  if [[ "${LITE_MODE}" -eq 1 ]]; then
    OUT_ZIP="${WORKSPACE_DIR}/SHADE_CV8508_submission_lite.zip"
  else
    OUT_ZIP="${WORKSPACE_DIR}/SHADE_CV8508_submission.zip"
  fi
fi

if [[ "${LITE_MODE}" -eq 1 ]]; then
  TOP_DIR_NAME="SHADE_CV8508_submission_lite"
  REQ_TARBALLS=(shade_eval_bundle_v1.tar.gz)
else
  TOP_DIR_NAME="SHADE_CV8508_submission"
  REQ_TARBALLS=(shade_eval_bundle_v1.tar.gz exp1_stim_v1.tar.gz exp2_stim_v1.tar.gz exp3_stim_v1.tar.gz exp4_stim_v1.tar.gz)
  if [[ "${FULL_EXP5}" -eq 1 ]]; then
    REQ_TARBALLS+=(exp5_stim_v1.tar.gz)
  fi
fi

for req in "${REQ_TARBALLS[@]}"; do
  if [[ ! -f "${RELEASE_DIR}/${req}" ]]; then
    echo "ERROR: Missing release tarball ${RELEASE_DIR}/${req}" >&2
    exit 1
  fi
done

STAGE_PARENT="$(mktemp -d "${TMPDIR:-/tmp}/shade_submission_stage_XXXXXX")"
trap 'rm -rf "${STAGE_PARENT}"' EXIT
STAGE="${STAGE_PARENT}/${TOP_DIR_NAME}"
mkdir -p "${STAGE}"

echo "=== Staging SHADE submission (lite=${LITE_MODE}, full_exp5=${FULL_EXP5}) in ${STAGE} ==="

# 1. Code, configs, docs, executed notebooks/HTML, survey protocol (no .git, no tools/, no LaTeX build files)
cp -a "${REPO_DIR}/src" "${STAGE}/src"
cp -a "${REPO_DIR}/scripts" "${STAGE}/scripts"
cp -a "${REPO_DIR}/configs" "${STAGE}/configs"
cp -a "${REPO_DIR}/docs" "${STAGE}/docs"
cp -a "${REPO_DIR}/notebooks" "${STAGE}/notebooks"
mkdir -p "${STAGE}/survey"
cp -a "${REPO_DIR}/survey/ANALYSIS_PLAN.md" "${STAGE}/survey/ANALYSIS_PLAN.md"
for f in environment.yml requirements.txt requirements-cpu.txt LICENSE LICENSE-DATA THIRD_PARTY.md CHANGELOG.md; do
  if [[ -f "${REPO_DIR}/${f}" ]]; then
    cp -a "${REPO_DIR}/${f}" "${STAGE}/${f}"
  fi
done

# Copy only canonical final-design results JSON and CSV tables (no legacy mixed results JSONs)
mkdir -p "${STAGE}/results/csv"
cp -a "${REPO_DIR}"/results/*_final.json "${STAGE}/results/"
cp -a "${REPO_DIR}/results/exp2_calibration_runs.json" "${STAGE}/results/"
cp -a "${REPO_DIR}/results/survey_v5_model_benchmarks.json" "${STAGE}/results/"
cp -a "${REPO_DIR}"/results/csv/*_final.csv "${STAGE}/results/csv/"

# Explicitly exclude team prose update notes, any renumbering helper artifacts, caches, and build outputs
rm -f "${STAGE}/docs/paper_update_notes.md" "${STAGE}/docs/renumber_inventory.md"
if [[ "${LITE_MODE}" -eq 1 ]]; then
  rm -rf "${STAGE}/docs/readme"
fi
rm -rf "${STAGE}/tools"
find "${STAGE}" -name "__pycache__" -type d -exec rm -rf {} +
find "${STAGE}" -name "*.pyc" -delete
find "${STAGE}" -name ".ipynb_checkpoints" -type d -exec rm -rf {} +
find "${STAGE}" -type f \( -name "*.aux" -o -name "*.log" -o -name "*.out" -o -name "*.bbl" -o -name "*.blg" \) -delete

# 2. Clean evaluation bundle (+ natural stimuli unless --lite)
mkdir -p "${STAGE}/data"
echo "Unpacking shade_eval_bundle_v1.tar.gz ..."
tar -xzf "${RELEASE_DIR}/shade_eval_bundle_v1.tar.gz" -C "${STAGE}/data"

if [[ "${LITE_MODE}" -eq 0 ]]; then
  echo "Unpacking Exp 1 natural stimuli (12 rooms x 9 conditions) ..."
  tar -xzf "${RELEASE_DIR}/exp1_stim_v1.tar.gz" -C "${STAGE}/data"

  echo "Unpacking Exp 2 natural corridor stimuli (4 rooms, 768x768) ..."
  mkdir -p "${STAGE}/data/exp2/corridors_stim"
  tar -xzf "${RELEASE_DIR}/exp2_stim_v1.tar.gz" -C "${STAGE}/data/exp2/corridors_stim" --strip-components=1

  echo "Unpacking Exp 3 natural footprint/crater stimuli (40 scenes overhead + upright angled/cropped) ..."
  tar -xzf "${RELEASE_DIR}/exp3_stim_v1.tar.gz" -C "${STAGE}/data"

  echo "Unpacking Exp 4 orbiting-sun stimuli (24 layouts, poles + bare floor) ..."
  mkdir -p "${STAGE}/data/exp4/stim_orbit"
  tar -xzf "${RELEASE_DIR}/exp4_stim_v1.tar.gz" -C "${STAGE}/data/exp4/stim_orbit" --strip-components=2

  if [[ "${FULL_EXP5}" -eq 1 ]]; then
    echo "Unpacking full Exp 5 stimuli (52 layouts, 4 worlds, 2,184 clips) ..."
    tar -xzf "${RELEASE_DIR}/exp5_stim_v1.tar.gz" -C "${STAGE}/data"
  else
    echo "Staging Exp 5 representative L00 2x2 + cal_real clips and masks across all 4 worlds (E1..E4) ..."
    for w in E1 E2 E3 E4; do
      mkdir -p "${STAGE}/data/exp5/stim/${w}/L00"
      cp -a "${ARCHIVE_DIR}/exp2b_factorial/full/stim/${w}/L00/meta.json" "${STAGE}/data/exp5/stim/${w}/L00/"
      cp -a "${ARCHIVE_DIR}/exp2b_factorial/full/stim/${w}/L00/masks.npz" "${STAGE}/data/exp5/stim/${w}/L00/"
      for c in v0.0_lam+0.0_orig v0.0_lam+1.0_orig v1.0_lam+0.0_orig v1.0_lam+1.0_orig cal_real_orig; do
        mkdir -p "${STAGE}/data/exp5/clips/${w}/L00/${c}"
        cp -a "${ARCHIVE_DIR}/exp2b_factorial/full/clips/${w}/L00/${c}/." "${STAGE}/data/exp5/clips/${w}/L00/${c}/"
      done
    done
  fi
else
  echo "Lite mode enabled: skipping stimulus PNG/JPG images (evaluation bundle only)."
fi

# 3. Top-level submission README.md (explicit Level (a) and Level (b) reproduction)
cat <<'READMEEOF' > "${STAGE}/README.md"
# SHADE: 3D Physics or 2D Shortcuts? Probing Human Perceptual Priors in Monocular Depth Models

This submission package contains the code, configurations, canonical result tables (`results/*_final.json` and `results/csv/*_final.csv`), executed teaching notebooks (`notebooks/explain/` and static HTML), human study protocol (`survey/ANALYSIS_PLAN.md`), and clean evaluation data (`data/`) for all five SHADE experiments (H1 to H3):

| Exp | Hypothesis | Name | Natural Stimulus Scope | Models | Canonical Results File |
|---:|---|---|---|---|---|
| 1 | H1 | Cast shadows | 12 rooms x 9 conditions (2,700 posed + 60 BG) | 11 | `results/exp1_cast_shadows_final.json` |
| 2 | H1 | Corridors | 4 rendered 768x768 corridors (`shadow off` vs `shadow on`, `R_GT = 1.901`) | 11 | `results/exp2_corridors_final.json` |
| 3 | H2 | Light from above | 40 3D footprints/craters (overhead 24-dir + upright angled + upright cropped Cam B) + ordinary SUN397 rotation fine-tuning | 18 (including 3 FT) | `results/exp3_light_from_above_final.json` |
| 4 | H2 | Moving light | 24 orbiting-sun layouts (3 static poles + bare floor, 16 frames/clip) | 14 | `results/exp4_moving_light_final.json` |
| 5 | H3 | Shadow vs. size | 52 layouts across 4 worlds (`E1`-`E4`), 4x5 factorial grid + `cal_real` (2,184 clips) | 14 | `results/exp5_shadow_vs_size_final.json` |

Package variants built by `make_submission.sh`:
- **Full package (`SHADE_CV8508_submission.zip`, ~1.1 GB):** Includes the complete 5-experiment per-image evaluation bundle plus all rendered stimuli for Exps 1 to 4 and representative 4-world (`E1`-`E4`) `L00` clips and masks for Exp 5 (run `bash make_submission.sh --full-exp5` to include all 52 Exp 5 layouts, ~9.1 GB).
- **Lite package (`SHADE_CV8508_submission_lite.zip`, ~65 MB):** Includes all code, configs, canonical final results/CSVs, executed notebooks/HTML, and the complete 5-experiment per-image evaluation bundle, with no stimulus images. Reproduces every reported number, CSV table, and main figure identically on CPU.
- **SUN397 photographs:** Never redistributed. Use `scripts/download_sun397.py` with `configs/sun397_splits.json` and `configs/sun397_test_manifest.json` to rebuild the ordinary-photo rotation fine-tuning split locally by image ID.

---

## 1. Environment and Dependencies

- **Analysis, reproduction, and inference environment (`environment.yml` / `requirements.txt`):**
  - Python 3.11
  - Core packages: `numpy`, `scipy`, `matplotlib`, `Pillow`, `PyYAML`, `torch`, `torchvision`, `transformers`, `timm`, `diffusers`, `accelerate`, `safetensors`, `huggingface-hub`, `einops`, `opencv-python-headless`, `pyarrow`
  - Optional for executing notebooks interactively: `jupyter`, `nbconvert`, `ipykernel`
- **Blender rendering environment (only required for Level (b) re-rendering from scratch):**
  - Separate Python 3.11 environment with `bpy==4.3.0`, `numpy==1.26.4`, `scipy==1.14.1`, `Pillow==13.0.0` (kept separate because Blender bundles its own OpenColorIO / OpenImageIO libraries).

Setup commands:

```bash
# Analysis & inference environment
conda env create -f environment.yml
conda activate shade-depth
# Or with pip inside an existing Python 3.11 environment:
pip install -r requirements.txt

# Optional: isolated Blender 4.3 rendering environment (Level (b) only)
conda create -n shade-blender python=3.11 -y
conda activate shade-blender
pip install bpy==4.3.0 numpy==1.26.4 scipy==1.14.1 Pillow==13.0.0
```

---

## 2. Two Levels of Reproduction

### Level (a): Recompute Every Reported Number From Saved Per-Image Readouts (CPU Only, ~25-30 s)

No GPU, no model downloads, and no Blender installation are required. Works identically in both the full and `--lite` submission packages.

Run from the unpacked archive root directory:

```bash
SHADE_DATA_DIR=./data REPRO_OUT_DIR=./repro_out bash scripts/reproduce_main.sh
```

Expected runtime and outputs:
- **Runtime:** ~20 to 30 seconds on a standard laptop CPU.
- **Verification output:** Prints `[PASS]` with `max_abs_diff=0.000000` for Experiments 1, 2, 3, 4, and 5 against `results/*_final.json`.
- **Generated files in `./repro_out/`:**
  - `csv/`: 7 CSV summary tables matching `results/csv/*_final.csv` byte-for-byte (`models_21_roster_final.csv`, `exp1_cast_shadows_final.csv`, `exp2_corridors_final.csv`, `exp3_sun397_rotation_final.csv`, `exp3_footprints_final.csv`, `exp4_moving_light_final.csv`, `exp5_shadow_vs_size_final.csv`).
  - `figures/`: 5 regenerated figures (`fig1_exp1_cast_shadow.png` through `fig5_exp5_factorial.png`).

To validate canonical final JSON invariants and regenerate CSVs/figures directly from `results/*_final.json`:

```bash
python3 scripts/reproduce_results.py --results-dir ./results --csv-dir ./repro_out/csv
python3 -m src.figures.make_all --results-dir ./results --out-dir ./repro_out/figures
```

---

### Level (b): Re-Render Stimuli and Re-Run Depth Models From Scratch (Blender 4.3 + GPU + Model Weights)

Level (b) re-renders the Cycles scenes, runs real neural depth/normal model inference, and re-runs the analysis and figure scripts from scratch.

#### Step 1: Download pretrained model weights (and optional SUN397 split for Exp 3 fine-tuning)

```bash
python3 scripts/download_models.py --models all
# Optional (Exp 3 rotation fine-tuning on ordinary SUN397 photos):
python3 scripts/download_sun397.py --out ./data/sun397
```

#### Step 2: Fast 1-example-per-experiment end-to-end verification (CPU, ~2-4 min)

Renders 1 Cycles scene per experiment (`--smoke`), runs real inference for 2 models (`da2_small` and `da2_base`) via `scripts/infer.py`, runs `scripts/analyze_exp1..5.py`, checks output schemas, and regenerates CSVs and figures:

```bash
BLENDER_PYTHON=/path/to/shade-blender/bin/python \
ENV_PYTHON=/path/to/shade-depth/bin/python \
SMOKE_THREADS=8 \
bash scripts/smoke_test.sh
```

#### Step 3: Full per-experiment pipelines (Render -> Infer -> Analyse -> Figure)

Set `BLENDER_PYTHON`, `ENV_PYTHON`, `DEVICE=cuda` (or `auto` on AMD ROCm / NVIDIA CUDA, 40-64 GB VRAM recommended for full 21-checkpoint runs), and `MODELS=all` (or a comma-separated subset such as `MODELS=da2_small,depthpro`):

| Exp | Exact Command | Hardware | Expected Runtime | Primary Outputs |
|---:|---|---|---|---|
| 1 | `BLENDER_PYTHON=... ENV_PYTHON=... DEVICE=auto MODELS=all bash scripts/run_exp1.sh` | CPU render + 1 GPU | ~45 min render + ~20 min infer | `outputs/exp1/exp1_cast_shadows_final.json`, `fig1_exp1_cast_shadow.png` |
| 2 | `BLENDER_PYTHON=... ENV_PYTHON=... DEVICE=auto MODELS=all bash scripts/run_exp2.sh` | CPU render + 1 GPU | ~5 min render + ~2 min infer | `outputs/exp2/exp2_corridors_final.json`, `fig2_exp2_corridors.png` |
| 3 | `BLENDER_PYTHON=... ENV_PYTHON=... DEVICE=auto MODELS=all bash scripts/run_exp3.sh` | CPU render + 1 GPU | ~30 min render + ~25 min infer | `outputs/exp3/exp3_light_from_above_final.json`, `fig3_exp3_light_from_above.png` |
| 3 (FT) | `python3 scripts/finetune_exp3.py --sun397-dir ./data/sun397 --out-dir ./outputs/exp3_ft` | 1 GPU (40+ GB) | ~3 h per model x 3 seeds (10k steps) | `outputs/exp3_ft/*_10000steps_s{0,1,2}.json` |
| 4 | `BLENDER_PYTHON=... ENV_PYTHON=... DEVICE=auto MODELS=all bash scripts/run_exp4.sh` | CPU render + 1 GPU | ~20 min render + ~25 min infer | `outputs/exp4/exp4_moving_light_final.json`, `fig4_exp4_moving_light.png` |
| 5 | `BLENDER_PYTHON=... ENV_PYTHON=... DEVICE=auto MODELS=all bash scripts/run_exp5.sh` | CPU render + 1 GPU | ~4 h render + ~90 min infer | `outputs/exp5/exp5_shadow_vs_size_final.json`, `fig5_exp5_factorial.png` |

Cluster batch templates matching the exact MI210 runs are also provided under `scripts/slurm/`.

---

## 3. Executed Teaching Notebooks

Six executed teaching notebooks and static HTML exports live in `notebooks/explain/` and `notebooks/explain/html/`:
- `00_index.ipynb` (overview and links)
- `01_exp1_cast_shadows.ipynb`
- `02_exp2_corridors.ipynb`
- `03_exp3_light_from_above.ipynb`
- `04_exp4_moving_light.ipynb`
- `05_exp5_shadow_vs_size.ipynb`

In the full package, every notebook executes top to bottom on CPU in under 1 minute using `./data` (total ~2 minutes across all 6 notebooks). In the `--lite` package, the notebooks and static HTML exports remain readable with all pre-rendered outputs and figures embedded.

---

## 4. Metric Grounding References

- Perturbation slope and cue weights: Young, Landy & Maloney (1993, DOI: `10.1016/0042-6989(93)90228-O`); Landy, Maloney, Johnston & Young (1995, DOI: `10.1016/0042-6989(94)00176-M`).
- Constancy ratios (Brunswik and Thouless): Thouless (1931, DOI: `10.1111/j.2044-8295.1931.tb00597.x`); Elner & Wright (2014, DOI: `10.1007/s10055-014-0257-x`).
- Light-from-above 24-direction sweep: Barnett-Cowan, Ernst & Bulthoff (2018, DOI: `10.1038/s41598-018-33625-2`); Sun & Perona (1998, DOI: `10.1038/630`); Ramachandran (1988, DOI: `10.1038/331163a0`); Howard, Bergstrom & Ohmi (1990, DOI: `10.1068/p190523`).
- Moving cast shadows: Kersten, Mamassian & Knill (1997, DOI: `10.1068/p260171`); Kersten, Knill, Mamassian & Bulthoff (1996, DOI: `10.1038/379031a0`).
- Model cue probing and depth alignment: van Dijk & de Croon (2019, DOI: `10.1109/ICCV.2019.00227`); Nugent et al. (2025, DOI: `10.48550/arXiv.2507.00981`); Danier et al. (2025, DOI: `10.1109/CVPR52734.2025.01867`); Ranftl et al. (2022, DOI: `10.1109/TPAMI.2020.3019967`); Geirhos et al. (2019, DOI: `10.48550/arXiv.1811.12231`).

---

## 5. Placeholders to Supply Before Submission

- `paper.pdf`: Placeholder 1-page PDF; swap in the team's final compiled paper PDF before submission.
- `LLM_USAGE.md`: Placeholder file for the team to complete before submission.
READMEEOF

# 4. Placeholder LLM_USAGE.md (strictly placeholder; no LLM usage prose)
cat <<'LLMEOF' > "${STAGE}/LLM_USAGE.md"
# LLM Usage Statement

PLACEHOLDER: Team fills in the LLM usage statement before submission.
LLMEOF

# 5. Placeholder 1-page paper.pdf (strictly placeholder; team supplies final paper.pdf)
"${ENV_PYTHON}" - "${STAGE}/paper.pdf" <<'PYEOF'
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

fig = plt.figure(figsize=(8.5, 11.0))
fig.text(
    0.5, 0.58,
    "SHADE Paper PDF Placeholder",
    ha="center", va="center", fontsize=22, fontweight="bold",
)
fig.text(
    0.5, 0.50,
    "PLACEHOLDER: Swap this file with the team's final compiled paper.pdf before submission.",
    ha="center", va="center", fontsize=12,
)
fig.savefig(sys.argv[1], format="pdf")
plt.close(fig)
PYEOF

# 6. Pre-zip structural and purity verification
"${ENV_PYTHON}" - "${STAGE}" "${LITE_MODE}" <<'PYEOF'
import sys
from pathlib import Path

stage = Path(sys.argv[1])
lite_mode = int(sys.argv[2]) == 1

# Verify excluded internal/build artifacts are absent
assert not (stage / "docs/paper_update_notes.md").exists(), "paper_update_notes.md must not be in zip"
assert not (stage / "docs/renumber_inventory.md").exists(), "renumber_inventory.md must not be in zip"
assert not (stage / "tools").exists(), "tools/ must not be in zip"

# Verify canonical final results only (no legacy mixed results JSONs)
res_jsons = sorted(p.name for p in (stage / "results").glob("*.json"))
expected_jsons = [
    "exp1_cast_shadows_final.json",
    "exp2_corridors_final.json",
    "exp3_light_from_above_final.json",
    "exp4_moving_light_final.json",
    "exp5_shadow_vs_size_final.json",
    "models_21_roster_final.json",
    "survey_v5_model_benchmarks.json",
]
assert res_jsons == expected_jsons, f"Unexpected results JSONs: {res_jsons}"

# Verify eval bundle exists in both modes
assert (stage / "data/exp1/per_room_readouts.json").is_file()
assert (stage / "data/exp2/corridors_meas.json").is_file()
assert (stage / "data/exp3/core_and_crop_meas.json").is_file()
assert (stage / "data/exp4/meas_orbit").is_dir()
assert (stage / "data/exp5/meas").is_dir()

if lite_mode:
    stim_imgs = [
        p for p in (stage / "data").rglob("*")
        if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
    ]
    assert len(stim_imgs) == 0, f"Lite mode must have 0 stimulus images in data/, found {len(stim_imgs)}"
else:
    exp1_rooms = sorted(p for p in (stage / "data/exp1").iterdir() if p.is_dir())
    assert len(exp1_rooms) == 12, f"Expected 12 Exp 1 rooms, got {len(exp1_rooms)}"
    allowed_exp1_conds = {"S1", "S2a", "S2b", "S2c", "S3_hard", "S3_med", "S3_soft", "N1", "N2"}
    exp1_posed = 0
    for rm in exp1_rooms:
        for png in rm.glob("*.png"):
            if png.name.startswith("BG_"):
                cond = png.stem[len("BG_"):]
                assert cond in allowed_exp1_conds, f"Unexpected Exp 1 BG file: {png.name}"
            else:
                cond = png.stem.rsplit("_e", 1)[0]
                assert cond in allowed_exp1_conds, f"Unexpected Exp 1 posed file: {png.name}"
                exp1_posed += 1
    assert exp1_posed == 2700, f"Expected 2700 Exp 1 posed PNGs, got {exp1_posed}"

    exp2_rooms = sorted(p for p in (stage / "data/exp2/corridors_stim").iterdir() if p.is_dir())
    assert len(exp2_rooms) == 4, f"Expected 4 Exp 2 corridors, got {len(exp2_rooms)}"

    exp3_core = sorted(p for p in (stage / "data/exp3/core_stim").iterdir() if p.is_dir())
    assert len(exp3_core) == 40, f"Expected 40 Exp 3 core relief scenes, got {len(exp3_core)}"
    exp3_crop_pngs = list((stage / "data/exp3/camB_cropped_stim").rglob("*.png"))
    assert all(p.name.endswith("_rot000.png") or p.name in ("el35_az000.png", "el35_az180.png") for p in exp3_crop_pngs)

    exp4_layouts = sorted(p for p in (stage / "data/exp4/stim_orbit").glob("L*") if p.is_dir())
    assert len(exp4_layouts) == 24, f"Expected 24 Exp 4 orbiting-sun layouts, got {len(exp4_layouts)}"

# Verify placeholders and absence of LaTeX build files, SUN397 pixels, or survey responses
assert (stage / "paper.pdf").is_file() and (stage / "paper.pdf").stat().st_size > 500
assert (stage / "LLM_USAGE.md").is_file()
assert (stage / "README.md").is_file()

forbidden_exts = {".aux", ".log", ".out", ".bbl", ".blg"}
file_count = 0
for p in stage.rglob("*"):
    if not p.is_file():
        continue
    file_count += 1
    low = str(p.relative_to(stage)).lower()
    assert p.suffix.lower() not in forbidden_exts, f"LaTeX build file found: {p}"
    if "sun397" in low and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
        raise AssertionError(f"SUN397 image found: {p}")
    if "response" in low and p.suffix.lower() in (".json", ".csv"):
        raise AssertionError(f"Survey response file found: {p}")
print(f"Pre-zip structural and purity check PASSED ({file_count} files staged, lite={lite_mode}, 0 forbidden files).")
PYEOF

# 7. Package into one portable zip archive (Python zipfile with ZIP64 + preserved Unix modes)
rm -f "${OUT_ZIP}"
mkdir -p "$(dirname "${OUT_ZIP}")"
echo "Creating ${OUT_ZIP} ..."
"${ENV_PYTHON}" - "${STAGE_PARENT}" "${TOP_DIR_NAME}" "${OUT_ZIP}" <<'PYEOF'
import shutil
import stat
import sys
import zipfile
from pathlib import Path

stage_parent = Path(sys.argv[1])
top_dir = sys.argv[2]
root = stage_parent / top_dir
out_zip = Path(sys.argv[3])

precompressed = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".gz", ".zip", ".npz", ".pdf"}
n_files = 0
with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, allowZip64=True) as zf:
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        arcname = str(p.relative_to(stage_parent))
        st = p.stat()
        zi = zipfile.ZipInfo.from_file(p, arcname=arcname)
        zi.external_attr = (stat.S_IMODE(st.st_mode) & 0xFFFF) << 16
        zi.compress_type = zipfile.ZIP_STORED if p.suffix.lower() in precompressed else zipfile.ZIP_DEFLATED
        with p.open("rb") as src, zf.open(zi, "w", force_zip64=True) as dst:
            shutil.copyfileobj(src, dst, length=1024 * 1024)
        n_files += 1
sz_mb = out_zip.stat().st_size / (1024 * 1024)
print(f"Created {out_zip} ({sz_mb:.2f} MB, {n_files} files).")
PYEOF
ls -lh "${OUT_ZIP}"
sha256sum "${OUT_ZIP}"
echo "=== DONE: ${OUT_ZIP} ==="
