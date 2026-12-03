# SHADE: 3D Physics or 2D Shortcuts? Probing Human Perceptual Priors in Monocular Depth Models

**SHADE** (**SH**adows, heuristics **A**nd **D**epth **E**stimation): code and reproducibility repository for CV8508.  
**Authors:** Arina Kharlamova, Guoran Hu, Abhishek Basu  
**Code Repository:** https://github.com/iabh1shekbasu/shade-depth  
**Project Website:** https://abasu.ai/CV8505-Project-Results/  
**Human Study (Survey v4):** https://incandescent-hotteok-387c0c.netlify.app/  
**Experiment Numbering Reference:** [docs/EXPERIMENT_NUMBERING.md](docs/EXPERIMENT_NUMBERING.md)

Development pilots are not included.

---

## Overview

A single image does not fix depth, so every monocular depth model has to rely on assumptions. People use well known priors for the same job: a cast shadow shows where an object sits, light is assumed to come from above, and a far object should look small. SHADE asks whether depth models use these cues the way the 3D scene says they should, or through simple patterns in the 2D image.

We turn five classic human experiments into controlled tests, grouped by hypothesis (**H1**: Experiments 1 and 2; **H2**: Experiments 3 and 4; **H3**: Experiment 5). Each test changes one cue and has a control that a 3D reasoner and a 2D shortcut would treat differently. Scenes are path traced in Blender 4.3 Cycles, so every pixel has exact depth; Experiment 3 also uses real SUN397 photos. We test **21 checkpoints** from five families: relative, metric, diffusion and video depth, and surface normals.

| Experiment | Hypothesis | Question | Main result |
|---|---|---|---|
| **1. Cast shadows** (12 rooms, 10 lighting conditions, 11 models) | **H1** | Does a shadow move the object, once shading on the object is controlled? | All 11 follow the shadow. Metric models show the cleanest effect (Depth Pro `+0.856 [0.771, 0.941]`). For Depth Anything models, 43 to 75% of the raw effect remains with the shadow switched off (`N2`), coming from floor light on the ball. |
| **2. Corridors and contact shadows** (4 corridors, 6 stage ladder, 6 models) | **H1** | Do contact shadows restore physical distance ratios in a corridor, and do they need a 3D scene? | With contact shadows, 5 of 6 models land within 6.4% of the true ratio 1.901 (Depth Pro 1.504 to 1.941). On blank grey or phase-scrambled backgrounds, Depth Pro, MoGe-2, and ZoeDepth stay near 0%, while Metric3D v2 reaches +26.7% on blank grey. |
| **3. Light from above** (`3a`: 30 SUN397 photos + fine-tuning; `3b`: 40 rendered reliefs, 18 checkpoints) | **H2** | Is the light prior tied to 3D scene gravity or to the top of the 2D image? | Rotation fine-tuning cuts upside-down error by 55 to 62%, yet 0 of 9 runs move the prior past 90 degrees. For footprints, an oblique view cuts flips from 48.6% to 28.6%; 75% of that gain comes from local oblique geometry, 25% from the horizon. |
| **4. Moving light, still ball** (24 layouts, 14 models) | **H2** | Can a model use stationary reference poles to tell a moving light from a moving object? | Every model reports positive false motion (8.0% to 79.1%). Single-frame metric models (Metric3D v2 10.9%, MoGe-2 14.7%, Depth Pro 17.2%) show less false motion than Video Depth Anything (20.6%, 25.9%). |
| **5. Shadow vs size** (4 worlds, 52 layouts, 2,184 clips, 14 models) | **H3** | How do models weigh a receding shadow against growing size across four 3D worlds? | Every model uses both cues in the expected directions (`bA > 0`, `bB < 0` in 14 of 14), but the shadow weight changes with the floor in 12 of 14 after Holm correction. |

For a note on ZoeDepth resizing in Experiment 2, see the Experiment 2 section of [docs/METHODS.md](docs/METHODS.md). For the mapping between presentation order and read-only archive folder names, see [docs/EXPERIMENT_NUMBERING.md](docs/EXPERIMENT_NUMBERING.md).

A matched online human study (`Survey v4`) uses the same images (**Part 1** pairs with Experiment 2; **Part 2** pairs with Experiment 3). Data collection is under way (target `N >= 20`).

All canonical numbers, 95% bootstrap confidence intervals, and full model tables live in [docs/FINAL_RESULTS.md](docs/FINAL_RESULTS.md).

---

## Repository Layout

```text
shade-depth/
├── README.md
├── CHANGELOG.md                  # Release and renumbering history
├── LICENSE                       # MIT license for source code
├── LICENSE-DATA                  # CC-BY-4.0 license for original results, configs, docs, survey assets
├── THIRD_PARTY.md                # Full audit of all 21 models, SUN397, Blender 4.3, and 100% procedural assets
├── environment.yml               # Conda environment (Python 3.11)
├── requirements.txt              # Pinned Python packages
├── configs/                      # One YAML config per experiment + SUN397 file-ID manifests
│   ├── exp1.yaml .. exp5.yaml
│   ├── sun397_splits.json        # Shard/seed definition for 6,141 train + 400 held-out + 30 test photos
│   └── sun397_test_manifest.json # Exact 30 zero-shot SUN397 test photo IDs
├── docs/
│   ├── EXPERIMENT_NUMBERING.md   # Presentation numbering table and read-only archive folder mapping
│   ├── FINAL_RESULTS.md          # Single source of truth for all final claims and tables
│   ├── DESIGN_DECISIONS.md       # Plain-English methodological reasoning for Exps 1-5 & Survey v4
│   ├── MODEL_TABLE.md            # Complete 21-checkpoint roster, raw output types, and conversions
│   └── METHODS.md                # Alignment, readout formulas, statistical testing, and reproducibility notes
├── notebooks/explain/            # 6 executable CPU teaching notebooks (00_index + 01..05) and HTML exports
├── src/
│   ├── config.py                 # YAML loader and unified deterministic seed setter
│   ├── rendering/                # Blender 4.3 Cycles library + one entry script per experiment
│   │   ├── pbr_library.py        # 100% procedural Cycles PBR shaders, camera rig, and GT depth helpers
│   │   ├── exp1_rooms.py         # Exp 1 (H1): 12 rooms x 10 lighting conditions
│   │   ├── exp2_corridors.py     # Exp 2 (H1): 4 calibrated corridors + 6-stage realism ladder
│   │   ├── exp3_footprints.py    # Exp 3 (H2): 40 footprints/craters x 4 materials x Cam A / Cam B / 256x256 crop
│   │   ├── exp4_moving_light.py  # Exp 4 (H2): 24 layouts (pure moving-shadow main + orbiting-sun side)
│   │   └── exp5_worlds.py        # Exp 5 (H3): 4 worlds x 52 layouts x 4x5 grid + empty-plate compositing
│   ├── models/                   # One wrapper per model family with exact raw_output_type & conversion
│   │   ├── base.py, registry.py
│   │   ├── da_v2.py, da3.py, dpt.py, depth_pro.py, moge2.py, metric3d_v2.py
│   │   ├── zoedepth.py, marigold.py, lotus.py, dsine.py, vda.py, depthcrafter.py
│   ├── measure/                  # Alignment, binary masks, and readouts (w_s, R, curvature/phi, A/G, 2x2 contrasts)
│   ├── stats/                    # Percentile bootstrap (10,000 resamples), Holm-Bonferroni, circular & permutation tests
│   └── figures/                  # One script per paper figure (fig1..fig5) + make_all.py
├── scripts/
│   ├── reproduce_main.sh         # Level (a) CPU-only reproduction of Exps 1-5 from packaged evaluation bundle
│   ├── smoke_test.sh             # Fresh-clone verification: renders 1 scene/exp, runs infer.py + analyze_expN.py, checks schemas & numbers
│   ├── infer.py                  # Runs models via src/models/registry.py on rendered Exp 1-5 stimuli (+ sphere check) and saves .npz maps
│   ├── analyze_exp1.py .. analyze_exp5.py # Reads predictions + ground truth and writes results/expN_*.json in the canonical schema
│   ├── finetune_exp3.py          # Equal-step 10,000-step rotation-consistency self-distillation on SUN397 (DA-V2-Small/Base/Large)
│   ├── reproduce_results.py      # Validates committed results/*.json, regenerates results/csv/*.csv, and verifies raw-archive parity
│   ├── download_models.py        # Downloads exact 21 Hugging Face / TorchHub checkpoints (no weights committed)
│   ├── download_sun397.py        # Reconstructs exact 30 test + 6,141 train + 400 held-out SUN397 splits by ID
│   ├── run_exp1.sh .. run_exp5.sh # End-to-end render -> infer.py -> analyze_expN.py -> figure entry scripts
│   └── slurm/                    # Parameterized SLURM templates (render.sbatch, infer.sbatch, finetune_exp3.sbatch)
├── tools/
│   └── renumber_experiments.py   # Single-pass collision-free renumbering utility
├── results/                      # Final machine-readable JSON & CSV tables (no renders, .npz, or checkpoints)
└── survey/                       # Survey v4 static web app, locked ANALYSIS_PLAN_V4.md + numbering addendum, analysis & E2E tests
```

---

## Setup

### 1. Python Inference & Analysis Environment
```bash
conda env create -f environment.yml
conda activate shade-depth
```

### 2. Blender 4.3 Rendering Environment (Separate)
Install Blender 4.3.0 with `bpy` (Python 3.11) in an isolated environment so its bundled OpenColorIO/OpenImageIO libraries do not conflict with PyTorch:
```bash
conda create -n cv8508-blender python=3.11 -y
conda activate cv8508-blender
pip install bpy==4.3.0 numpy==1.26.4 scipy==1.14.1 Pillow==13.0.0
```
If running on headless Linux without system X11 libraries, set `BLENDER_X11_LIBS=/path/to/libX11_dir` before invoking the renderers or `scripts/smoke_test.sh`.

### 3. Download Models and SUN397 Splits
No model weights or third-party dataset photos are committed to this repository.
```bash
# Download all 21 exact checkpoints into your Hugging Face / Torch cache
python scripts/download_models.py --models all

# Reconstruct exact SUN397 splits (30 test + 6,141 train + 400 held-out) from tanganke/sun397
python scripts/download_sun397.py --out data/sun397
```

---

## Quick Verification (`smoke_test.sh`)

Run the end-to-end smoke test on a fresh clone. It renders 1 Blender 4.3 Cycles scene per experiment (Exp 1 to Exp 5), runs `scripts/infer.py` with 2 real monocular models (`DA-V2-Small` and `DA-V2-Base`), runs `scripts/analyze_exp1.py .. analyze_exp5.py` and checks that output JSON keys match `results/exp1..5_*.json`, validates canonical numbers via `scripts/reproduce_results.py`, and generates all 5 paper figures:

```bash
BLENDER_PYTHON=/path/to/blender_env/bin/python \
ENV_PYTHON=/path/to/env/bin/python \
bash scripts/smoke_test.sh
```

---

## Reproducing Results, Tables, and Figures

### Level (a): Main Results from Packaged Data (CPU, Minutes)
```bash
# Unpack shade_eval_bundle_v1.tar.gz into data/ (or set SHADE_DATA_DIR) and verify Exps 1-5 + tables + figures:
bash scripts/reproduce_main.sh
```

### What Each Script Does
- `scripts/reproduce_main.sh`: runs CPU-only reproduction of all five experiments from the packaged evaluation bundle, rebuilds all CSV tables and 5 paper figures, diffs every regenerated value against `results/*.json`, and prints PASS or FAIL per experiment.
- `scripts/reproduce_results.py`: validates the committed `results/exp1..5_*.json` files, regenerates `results/csv/*.csv`, checks canonical numbers, and (when passed `--raw-exp1`, `--raw-exp2`, `--raw-exp5` or `RAW_EXP*_JSON`) re-runs bootstrap and statistical tests on raw per-unit JSON archives. It does not run model inference.
- `python -m src.figures.make_all`: plots paper figures `fig1` to `fig5` from a `results/` JSON directory.
- `scripts/infer.py`: loads checkpoints through `src/models/registry.py`, runs inference on rendered stimuli for `--exp exp1|exp2|exp3|exp4|exp5`, saves compressed `.npz` depth/normal maps, and runs the 90% Lambertian sphere sanity check when `--sphere-check` is passed.
- `scripts/analyze_exp1.py .. scripts/analyze_exp5.py`: read saved `.npz` predictions (or per-unit archive measurements) plus ground truth masks/depths and compute the experiment metrics, bootstrap CIs, corridor distance ratios, cosine tuning fits, flip rates, signed `A/G` false motion, and across-world permutation tests in the `results/expN_*.json` schema. (`analyze_exp2.py` covers the 4 calibrated corridors; the 6-stage realism ladder assets live in `survey/`. `analyze_exp3.py` covers the 3D footprints/craters, cropped Cam B, cosine tuning, and sphere check; SUN397 fine-tuning consistency is output by `finetune_exp3.py`.)
- `scripts/finetune_exp3.py`: runs the equal-step 10,000-step rotation-consistency self-distillation loop on SUN397 (frozen upright teacher, rotated student, `ssi_loss`, batch size 16, lr `1e-5` backbone / `1e-4` head, 3 seeds) and evaluates global 180 deg consistency on the held-out split.

### Regenerate Tables & Paper Figures from `results/`
```bash
# Validate all JSON tables, regenerate results/csv/*.csv, and verify canonical numbers
python scripts/reproduce_results.py

# Regenerate all 5 paper figures into figures_out/
python -m src.figures.make_all --results-dir results --out-dir figures_out
```

### Full Experiment Pipelines
Each experiment has a single shell entry point (`render -> infer.py -> analyze_expN.py -> figure`), configurable via `configs/expN.yaml` and environment variables (`DATA_ROOT`, `OUT_ROOT`, `MODELS`, `BLENDER_PYTHON`, `ENV_PYTHON`):
```bash
bash scripts/run_exp1.sh   # Exp 1 (H1): Render rooms -> infer -> analyze_exp1.py -> Figure 1
bash scripts/run_exp2.sh   # Exp 2 (H1): Render 4 corridors -> infer -> analyze_exp2.py -> Figure 2
bash scripts/run_exp3.sh   # Exp 3 (H2): Reconstruct SUN397 + render reliefs -> infer (+ sphere check) -> analyze_exp3.py -> Figure 3
bash scripts/run_exp4.sh   # Exp 4 (H2): Render moving-light clips -> infer -> analyze_exp4.py -> Figure 4
bash scripts/run_exp5.sh   # Exp 5 (H3): Render 4x5 worlds -> infer -> analyze_exp5.py -> Figure 5
```
For Experiment 3 rotation fine-tuning on GPU, run `scripts/finetune_exp3.py` directly or submit `scripts/slurm/finetune_exp3.sbatch`. Parameterized SLURM templates are provided in `scripts/slurm/` (`render.sbatch`, `infer.sbatch`, `finetune_exp3.sbatch`).

---

## Hardware & Expected Runtimes

All experiments were run on **AMD Instinct MI210 (64 GB, ROCm 7.0)** GPU nodes for inference/fine-tuning and **AMD EPYC 9334 32-core** CPU nodes for Blender 4.3 Cycles rendering.

| Experiment | Stimulus Rendering (Cycles CPU, 32 cores) | Model Inference / Fine-Tuning (1x MI210 64 GB GPU) |
|---|---|---|
| Exp 1 (H1: 12 rooms x 10 conditions, 11 models) | ~2.5 h (64 spp, 512x512) | ~1.5 h total (~0.5 h Marigold ens=10 x 3 seeds) |
| Exp 2 (H1: 4 corridors + 6-stage ladder, 6 models) | ~0.2 h (64 spp, 768x768) | ~0.1 h total |
| Exp 3 (H2: SUN397 zero-shot + 9x 10k FT + 40 relief scenes) | ~3.0 h (40 spp, Cam A + Cam B + crops) | ~11.0 h total (9 equal-step 10k FT runs + 18 relief sweeps) |
| Exp 4 (H2: 24 layouts, pure + orbiting, 14 models) | ~1.5 h (48 spp, 16-frame clips) | ~2.0 h total |
| Exp 5 (H3: 4 worlds x 52 layouts x 4x5 grid, 14 models) | ~6.0 h (28 spp, 512x384, 16-frame clips) | ~9.5 h total (DepthCrafter & Marigold dominate) |
| Smoke test (`scripts/smoke_test.sh`, CPU only) | ~0.3 min (5 scenes, 8 spp, 256x192 to 384x384) | ~0.3 min (2 models on CPU) |

---

## Human Study (`survey/`)

The `survey/` directory contains the static source for **Survey v4** (`index.html`, `design_v4.json`, `design_v4.js`, stimulus assets, locked `ANALYSIS_PLAN_V4.md`, `ANALYSIS_PLAN_V4_ADDENDUM_NUMBERING.md`, `analyze_survey_v4.py`, and `test_survey_v4_e2e.py`):
- **Part 1 (pairs with Exp 2):** 35 trials (2 practice + 30 main across the 6-stage ladder + 3 blank-grey catch trials).
- **Part 2 (pairs with Exp 3):** 28 trials (2 practice + 24 balanced footprint/crater trials + 2 oblique catch trials).
- **Privacy:** No participant data or identifying names are included in this repository.

---

## Licenses

- **Source code:** MIT License ([LICENSE](LICENSE)).
- **Original results tables, configurations, documentation, and procedural survey assets:** Creative Commons Attribution 4.0 International ([LICENSE-DATA](LICENSE-DATA)).
- **Third-party models, Blender 4.3, and SUN397:** See [THIRD_PARTY.md](THIRD_PARTY.md) for exact licenses and redistribution terms.
