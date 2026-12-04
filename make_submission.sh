#!/usr/bin/env bash
# Build the self-contained SHADE Dec 15 submission zip:
#   code + clean dataset (natural stimuli + full per-unit eval bundle) +
#   README.md + placeholder paper.pdf + placeholder LLM_USAGE.md.
#
# Usage:
#   bash make_submission.sh [--full-exp5] [--out /path/to/SHADE_CV8508_submission.zip]
#
# By default, packages all natural stimuli for Exps 1 to 4 plus the complete
# Exp 5 evaluation bundle (all 52 layouts) and representative L00 2x2 + cal_real
# clips across all 4 worlds (~1.1 GB zip). Pass --full-exp5 to include all
# 52 Exp 5 layouts (2,184 clips, ~9.1 GB zip).
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_DIR="$(cd "${REPO_DIR}/.." && pwd)"
RELEASE_DIR="${SHADE_RELEASE_DIR:-${WORKSPACE_DIR}/shade_dataset_release}"
ARCHIVE_DIR="${SHADE_ARCHIVE_DIR:-${WORKSPACE_DIR}/blender_cvpr_upgrade}"
ENV_PYTHON="${ENV_PYTHON:-${WORKSPACE_DIR}/notebooks/env/bin/python}"
if [[ ! -x "${ENV_PYTHON}" ]]; then
  ENV_PYTHON="$(command -v python3)"
fi

FULL_EXP5=0
OUT_ZIP="${WORKSPACE_DIR}/SHADE_CV8508_submission.zip"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --full-exp5)
      FULL_EXP5=1
      shift
      ;;
    --out)
      OUT_ZIP="$2"
      shift 2
      ;;
    -h|--help)
      sed -n '2,12p' "${BASH_SOURCE[0]}"
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 1
      ;;
  esac
done

for req in shade_eval_bundle_v1.tar.gz exp1_stim_v1.tar.gz exp2_stim_v1.tar.gz exp3_stim_v1.tar.gz exp4_stim_v1.tar.gz; do
  if [[ ! -f "${RELEASE_DIR}/${req}" ]]; then
    echo "ERROR: Missing release tarball ${RELEASE_DIR}/${req}" >&2
    exit 1
  fi
done
if [[ "${FULL_EXP5}" -eq 1 && ! -f "${RELEASE_DIR}/exp5_stim_v1.tar.gz" ]]; then
  echo "ERROR: --full-exp5 requires ${RELEASE_DIR}/exp5_stim_v1.tar.gz" >&2
  exit 1
fi

STAGE_PARENT="$(mktemp -d "${TMPDIR:-/tmp}/shade_submission_stage_XXXXXX")"
trap 'rm -rf "${STAGE_PARENT}"' EXIT
STAGE="${STAGE_PARENT}/SHADE_CV8508_submission"
mkdir -p "${STAGE}"

echo "=== Staging SHADE submission in ${STAGE} ==="

# 1. Code, configs, docs, notebooks, survey protocol (excluding .git, caches, legacy mixed results, and private responses)
cp -a "${REPO_DIR}/src" "${STAGE}/src"
cp -a "${REPO_DIR}/scripts" "${STAGE}/scripts"
cp -a "${REPO_DIR}/configs" "${STAGE}/configs"
cp -a "${REPO_DIR}/docs" "${STAGE}/docs"
cp -a "${REPO_DIR}/notebooks" "${STAGE}/notebooks"
mkdir -p "${STAGE}/survey"
cp -a "${REPO_DIR}/survey/ANALYSIS_PLAN_V5.md" "${STAGE}/survey/ANALYSIS_PLAN_V5.md"
for f in environment.yml requirements.txt LICENSE LICENSE-DATA THIRD_PARTY.md CHANGELOG.md; do
  if [[ -f "${REPO_DIR}/${f}" ]]; then
    cp -a "${REPO_DIR}/${f}" "${STAGE}/${f}"
  fi
done

# Copy only canonical final-design results JSON and CSV tables (no mixed legacy JSONs)
mkdir -p "${STAGE}/results/csv"
cp -a "${REPO_DIR}"/results/*_final.json "${STAGE}/results/"
cp -a "${REPO_DIR}/results/survey_v5_model_benchmarks.json" "${STAGE}/results/"
cp -a "${REPO_DIR}"/results/csv/*_final.csv "${STAGE}/results/csv/"

# Exclude internal migration/renumbering helper docs not needed in clean submission
rm -f "${STAGE}/docs/renumber_inventory.md" "${STAGE}/docs/paper_update_notes.md"
# Exclude build_final_results.py parity bridge only if desired? Keep scripts intact, remove caches
find "${STAGE}" -name "__pycache__" -type d -exec rm -rf {} +
find "${STAGE}" -name "*.pyc" -delete
find "${STAGE}" -name ".ipynb_checkpoints" -type d -exec rm -rf {} +

# 2. Clean evaluation bundle + natural stimuli used in reported results
mkdir -p "${STAGE}/data"
echo "Unpacking shade_eval_bundle_v1.tar.gz ..."
tar -xzf "${RELEASE_DIR}/shade_eval_bundle_v1.tar.gz" -C "${STAGE}/data"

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

# 3. Top-level submission README.md (self-contained, plain academic English)
cat <<'READMEEOF' > "${STAGE}/README.md"
# SHADE: Shadow-and-Shading Depth Priors in Monocular and Video Depth Models

This submission package contains the code, canonical result tables, teaching notebooks, and clean evaluation dataset for the five SHADE experiments (H1 to H3):

| Exp | Hypothesis | Name | Natural Stimuli Included | Models | Canonical Results File |
|---:|---|---|---|---|---|
| 1 | H1 | Cast shadows | 12 rooms x 9 conditions (2,700 posed + 60 BG) in `data/exp1/` | 11 | `results/exp1_cast_shadows_final.json` |
| 2 | H1 | Corridors | 4 rendered 768x768 corridors (`shadow off` vs `shadow on`) in `data/exp2/corridors_stim/` | 6 | `results/exp2_corridors_final.json` |
| 3 | H2 | Light from above | 40 3D footprints/craters (overhead 24-dir + upright angled + upright cropped Cam B) in `data/exp3/` | 18 (+ 3 FT) | `results/exp3_light_from_above_final.json` |
| 4 | H2 | Moving light | 24 orbiting-sun layouts (poles + bare floor) in `data/exp4/stim_orbit/` | 14 | `results/exp4_moving_light_final.json` |
| 5 | H3 | Shadow vs. size | Full 52-layout evaluation bundle + 4-world (`E1`-`E4`) `L00` demo clips in `data/exp5/` | 14 | `results/exp5_shadow_vs_size_final.json` |

Note on third-party and large stimuli:
- SUN397 photographs are not redistributed. Use `scripts/download_sun397.py` with `configs/sun397_splits.json` and `configs/sun397_test_manifest.json` to rebuild the rotation fine-tuning split locally by image ID.
- Complete Experiment 5 per-clip model measurements for all 52 layouts (2,184 clips) are included in `data/exp5/` so every reported metric reproduces exactly on CPU. All 52 layouts of raw PNG frames can be re-rendered with `src/rendering/exp5_worlds.py` or packaged with `bash make_submission.sh --full-exp5`.

## 1. Environment and Dependencies

Core Python stack (CPU reproduction, analysis, figures, and teaching notebooks):
- Python 3.11 (`environment.yml`)
- Core packages (`requirements.txt`): `numpy`, `scipy`, `matplotlib`, `Pillow`, `PyYAML`, `torch`, `torchvision`, `transformers`, `timm`, `diffusers`, `accelerate`, `safetensors`, `huggingface-hub`, `einops`, `opencv-python-headless`, `pyarrow`
- Optional for live notebook execution: `jupyter`, `nbconvert`, `ipykernel`
- Optional for full Cycles re-rendering from scratch: Blender 4.3.0 (`bpy==4.3.0`) in a separate Python 3.11 environment

Quick environment setup:

```bash
conda env create -f environment.yml
conda activate shade-depth
# Or with pip into an existing Python 3.11 environment:
pip install -r requirements.txt
```

## 2. Exact CPU Reproduction (All 5 Experiments, Tables, and Figures)

Unzip the archive and run from the `SHADE_CV8508_submission/` directory:

```bash
SHADE_DATA_DIR=./data REPRO_OUT_DIR=./repro_out bash scripts/reproduce_main.sh
```

Expected runtime and outputs:
- **Runtime:** 10 to 25 seconds on a standard laptop CPU (no GPU and no Blender required).
- **Stdout checks:** Prints `[PASS]` with `max_abs_diff=0.000000` for Experiments 1, 2, 3, 4, and 5 against `results/*_final.json`.
- **Outputs written to `./repro_out/`:**
  - `csv/`: 7 regenerated CSV tables (`models_21_roster_final.csv`, `exp1_cast_shadows_final.csv`, `exp2_corridors_final.csv`, `exp3_sun397_rotation_final.csv`, `exp3_footprints_final.csv`, `exp4_moving_light_final.csv`, `exp5_shadow_vs_size_final.csv`).
  - `figures/`: 5 regenerated figures (`fig1_exp1_cast_shadow.png` through `fig5_exp5_factorial.png`).

To run only CSV validation and figure regeneration from `results/*_final.json`:

```bash
python3 scripts/reproduce_results.py --results-dir ./results --csv-dir ./repro_out/csv
python3 -m src.figures.make_all --results-dir ./results --out-dir ./repro_out/figures
```

## 3. Running Each Experiment End-to-End (Render -> Infer -> Analyse -> Figure)

Each experiment has a dedicated end-to-end shell pipeline under `scripts/` (`BLENDER_PYTHON` points to Python 3.11 with `bpy==4.3.0`; `ENV_PYTHON` points to the inference environment):

| Exp | Command | Expected Runtime (GPU + CPU Render) | Primary Output |
|---:|---|---|---|
| 1 | `DATA_ROOT=./data/exp1 bash scripts/run_exp1.sh` | ~45 min render (CPU) + ~20 min infer (1 GPU) | `outputs/exp1/exp1_cast_shadows_final.json`, `fig1_exp1_cast_shadow.png` |
| 2 | `DATA_ROOT=./data/exp2/corridors_stim bash scripts/run_exp2.sh` | ~5 min render (CPU) + ~2 min infer (1 GPU) | `outputs/exp2/exp2_corridors_final.json`, `fig2_exp2_corridors.png` |
| 3 | `DATA_ROOT=./data/exp3 bash scripts/run_exp3.sh` | ~30 min render (CPU) + ~25 min infer (1 GPU) | `outputs/exp3/exp3_light_from_above_final.json`, `fig3_exp3_light_from_above.png` |
| 4 | `DATA_ROOT=./data/exp4/stim_orbit bash scripts/run_exp4.sh` | ~20 min render (CPU) + ~25 min infer (1 GPU) | `outputs/exp4/exp4_moving_light_final.json`, `fig4_exp4_moving_light.png` |
| 5 | `DATA_ROOT=./data/exp5 bash scripts/run_exp5.sh` | ~4 h render (CPU) + ~90 min infer (1 GPU) | `outputs/exp5/exp5_shadow_vs_size_final.json`, `fig5_exp5_factorial.png` |

Download pretrained model checkpoints (optional, only required for re-running inference):

```bash
python3 scripts/download_models.py --models all
```

## 4. Interactive Teaching Notebooks

Six executed teaching notebooks and static HTML exports live in `notebooks/explain/` and `notebooks/explain/html/`:
- `00_index.ipynb` (overview and links)
- `01_exp1_cast_shadows.ipynb`
- `02_exp2_corridors.ipynb`
- `03_exp3_light_from_above.ipynb`
- `04_exp4_moving_light.ipynb`
- `05_exp5_shadow_vs_size.ipynb`

Each notebook runs top to bottom on CPU in under 1 minute using `./data` (total runtime across all 6 notebooks ~2 minutes).

## 5. Metric Grounding References

- Perturbation slope and cue weights: Young, Landy & Maloney (1993, DOI: `10.1016/0042-6989(93)90228-O`); Landy, Maloney, Johnston & Young (1995, DOI: `10.1016/0042-6989(94)00176-M`).
- Constancy ratios (Brunswik and Thouless): Thouless (1931, DOI: `10.1111/j.2044-8295.1931.tb00597.x`); Elner & Wright (2014, DOI: `10.1007/s10055-014-0257-x`).
- Light-from-above 24-direction sweep: Barnett-Cowan, Ernst & Bulthoff (2018, DOI: `10.1038/s41598-018-33625-2`); Sun & Perona (1998, DOI: `10.1038/630`); Ramachandran (1988, DOI: `10.1038/331163a0`); Howard, Bergstrom & Ohmi (1990, DOI: `10.1068/p190523`).
- Moving cast shadows: Kersten, Mamassian & Knill (1997, DOI: `10.1068/p260171`); Kersten, Knill, Mamassian & Bulthoff (1996, DOI: `10.1038/379031a0`).
- Model cue probing and depth alignment: van Dijk & de Croon (2019, DOI: `10.1109/ICCV.2019.00227`); Nugent et al. (2025, DOI: `10.48550/arXiv.2507.00981`); Danier et al. (2025, DOI: `10.1109/CVPR52734.2025.01867`); Ranftl et al. (2022, DOI: `10.1109/TPAMI.2020.3019967`); Geirhos et al. (2019, DOI: `10.48550/arXiv.1811.12231`).

## 6. Placeholders to Supply Before Submission

- `paper.pdf`: Placeholder 1-page PDF; swap in the team's final compiled paper PDF before submission.
- `LLM_USAGE.md`: Placeholder file for the team to complete before submission.
READMEEOF

# 4. Placeholder LLM_USAGE.md (strictly placeholder; no LLM usage prose)
cat <<'LLMEOF' > "${STAGE}/LLM_USAGE.md"
# LLM Usage Statement

PLACEHOLDER: Team fills in the LLM usage statement before submission.
LLMEOF

# 5. Placeholder 1-page paper.pdf (strictly placeholder; team replaces with final paper.pdf)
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
    "PLACEHOLDER: Replace this file with the team's final compiled paper.pdf before submission.",
    ha="center", va="center", fontsize=12,
)
fig.savefig(sys.argv[1], format="pdf")
plt.close(fig)
PYEOF

# 6. Pre-zip structural and purity verification (positive invariants + no SUN397 pixels or survey responses)
"${ENV_PYTHON}" - "${STAGE}" <<'PYEOF'
import sys
from pathlib import Path

stage = Path(sys.argv[1])

# Verify canonical final results only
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

# Verify positive counts for natural stimuli in data/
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
assert all(p.name.endswith("_rot000.png") or p.name in ("el35_az000.png", "el35_az180.png") for p in exp3_crop_pngs), (
    "Unexpected orientation in Exp 3 camB_cropped_stim"
)

exp4_layouts = sorted(p for p in (stage / "data/exp4/stim_orbit").glob("L*") if p.is_dir())
assert len(exp4_layouts) == 24, f"Expected 24 Exp 4 orbiting-sun layouts, got {len(exp4_layouts)}"

# Verify placeholders and absence of SUN397 images or survey response files
assert (stage / "paper.pdf").is_file() and (stage / "paper.pdf").stat().st_size > 500
assert (stage / "LLM_USAGE.md").is_file()
assert (stage / "README.md").is_file()

file_count = 0
for p in stage.rglob("*"):
    if not p.is_file():
        continue
    file_count += 1
    low = str(p.relative_to(stage)).lower()
    if "sun397" in low and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
        raise AssertionError(f"SUN397 image found: {p}")
    if "response" in low and p.suffix.lower() in (".json", ".csv"):
        raise AssertionError(f"Survey response file found: {p}")
print(f"Pre-zip structural and purity check PASSED ({file_count} files staged, 0 forbidden files).")
PYEOF

# 7. Package into one portable zip archive (using Python zipfile with ZIP64 + preserved Unix modes)
rm -f "${OUT_ZIP}"
mkdir -p "$(dirname "${OUT_ZIP}")"
echo "Creating ${OUT_ZIP} ..."
"${ENV_PYTHON}" - "${STAGE_PARENT}" "${OUT_ZIP}" <<'PYEOF'
import shutil
import stat
import sys
import zipfile
from pathlib import Path

stage_parent = Path(sys.argv[1])
root = stage_parent / "SHADE_CV8508_submission"
out_zip = Path(sys.argv[2])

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
