# SHADE: 3D Physics or 2D Shortcuts? Probing Human Perceptual Priors in Monocular Depth Models

**SHADE** (**SH**adows, heuristics **A**nd **D**epth **E**stimation): code and reproducibility repository for CV8508.  
**Authors:** Arina Kharlamova, Guoran Hu, Abhishek Basu  
**Code Repository:** https://github.com/iabh1shekbasu/shade-depth  
**Project Website:** https://abasu.ai/CV8505-Project-Results/  
**Human Study (Survey v4):** https://incandescent-hotteok-387c0c.netlify.app/

Development pilots are not included.

---

## Overview

A single image does not fix depth, so every monocular depth model has to rely on assumptions. People use well known priors for the same job: a cast shadow shows where an object sits, light is assumed to come from above, and a far object should look small. SHADE asks whether depth models use these cues the way the 3D scene says they should, or through simple patterns in the 2D image.

We turn five classic human experiments into controlled tests. Each test changes one cue and has a control that a 3D reasoner and a 2D shortcut would treat differently. Scenes are path traced in Blender 4.3 Cycles, so every pixel has exact depth; Experiment 4 also uses real SUN397 photos. We test **21 checkpoints** from five families: relative, metric, diffusion and video depth, and surface normals.

| Experiment | Question | Main result |
|---|---|---|
| **1. Cast shadows** (12 rooms, 10 lighting conditions, 11 models) | Does a shadow move the object, once shading on the object is controlled? | All 11 follow the shadow. Metric models show the cleanest effect (Depth Pro `+0.856 [0.771, 0.941]`). For Depth Anything models, 43 to 75% of the raw effect remains with the shadow switched off (`N2`), coming from floor light on the ball. |
| **2. Shadow against size** (4 worlds, 52 layouts, 2,184 clips, 14 models) | How do models weigh a receding shadow against a growing size? | Every model uses both cues the right way (`bA > 0`, `bB < 0` in 14 of 14), but the shadow weight changes with the floor in 12 of 14 after Holm correction. |
| **3. Moving light** (24 layouts, 14 models) | Can a model tell a moving light from a moving object? | Every model reports false motion (8.0% to 79.1%). The best are single frame metric models (Metric3D v2 10.9%, MoGe-2 14.7%, Depth Pro 17.2%), ahead of Video Depth Anything (20.6%, 25.9%). |
| **4. Light from above** (30 SUN397 photos, 40 rendered reliefs, 18 checkpoints) | Is the light prior tied to gravity or to the top of the image? | Rotation fine tuning cuts upside down error by 55 to 62%, yet 0 of 9 runs move the prior past 90 degrees. For footprints, an oblique view cuts flips from 48.6% to 28.6%; 75% of that gain comes from the surface itself, 25% from the horizon. |
| **5. Corridors** (4 corridors, 6 stage ladder, 6 models) | Do contact shadows fix distance in a corridor? | With contact shadows, 5 of 6 models land within 6.4% of the true ratio 1.901 (Depth Pro 1.504 to 1.941). On a blank or scrambled background the shadow alone does not help. |

A matched online human study (`Survey v4`) uses the same images. Data collection is under way (target `N >= 20`).

All canonical numbers, 95% bootstrap confidence intervals, and full model tables live in [docs/FINAL_RESULTS.md](docs/FINAL_RESULTS.md).

---

## Repository Layout

```text
shade-depth/
├── README.md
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
│   ├── FINAL_RESULTS.md          # Single source of truth for all final claims and tables
│   ├── DESIGN_DECISIONS.md       # Plain-English methodological reasoning for Exps 1-5 & Survey v4
│   ├── MODEL_TABLE.md            # Complete 21-checkpoint roster, raw output types, and conversions
│   └── METHODS.md                # Alignment, readout formulas, statistical testing, and reproducibility notes
├── src/
│   ├── config.py                 # YAML loader and unified deterministic seed setter
│   ├── rendering/                # Blender 4.3 Cycles library + one entry script per experiment
│   │   ├── pbr_library.py        # 100% procedural Cycles PBR shaders, camera rig, and GT depth helpers
│   │   ├── exp1_rooms.py         # 12 rooms x 10 lighting conditions
│   │   ├── exp2_worlds.py        # 4 worlds x 52 layouts x 4x5 grid + empty-plate compositing
│   │   ├── exp3_moving_light.py  # 24 layouts (pure moving-shadow main + orbiting-sun side)
│   │   ├── exp4_footprints.py    # 40 footprints/craters x 4 materials x Cam A / Cam B / 256x256 crop
│   │   └── exp5_corridors.py     # 4 calibrated corridors + 6-stage realism ladder
│   ├── models/                   # One wrapper per model family with exact raw_output_type & conversion
│   │   ├── base.py, registry.py
│   │   ├── da_v2.py, da3.py, dpt.py, depth_pro.py, moge2.py, metric3d_v2.py
│   │   ├── zoedepth.py, marigold.py, lotus.py, dsine.py, vda.py, depthcrafter.py
│   ├── measure/                  # Alignment, binary masks, and readouts (w_s, pull, logistic, A/G, curvature, phi, R)
│   ├── stats/                    # Percentile bootstrap (10,000 resamples), Holm-Bonferroni, circular & permutation tests
│   └── figures/                  # One script per paper figure (fig1..fig5) + make_all.py
├── scripts/
│   ├── smoke_test.sh             # Fresh-clone verification: renders 1 scene/exp + runs 2 models + checks shapes & numbers
│   ├── reproduce_results.py      # Regenerates results/ CSVs & verifies parity against results/*.json (and raw archives)
│   ├── download_models.py        # Downloads exact 21 Hugging Face / TorchHub checkpoints (no weights committed)
│   ├── download_sun397.py        # Reconstructs exact 30 test + 6,141 train + 400 held-out SUN397 splits by ID
│   ├── run_exp1.sh .. run_exp5.sh # End-to-end render -> infer -> analyse -> figures pipelines
│   └── slurm/                    # Parameterized SLURM templates (cluster settings via env vars only)
├── results/                      # Final machine-readable JSON & CSV tables (no renders, .npz, or checkpoints)
└── survey/                       # Survey v4 static web app, 28-trial Part 2 design, analysis & E2E test scripts (no data)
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

Run the end-to-end smoke test on a fresh clone. It renders 1 Blender 4.3 Cycles scene per experiment (Exp 1 to Exp 5), runs 2 real monocular models (`DA-V2-Small` and `DA-V2-Base`), checks output shapes and finiteness, executes all five measurement modules, and verifies known canonical numbers in `results/`:

```bash
BLENDER_PYTHON=/path/to/blender_env/bin/python \
ENV_PYTHON=/path/to/env/bin/python \
bash scripts/smoke_test.sh
```

---

## Reproducing Results, Tables, and Figures

### Regenerate Tables & Paper Figures from `results/`
```bash
# Validate all JSON tables, regenerate results/csv/*.csv, and verify canonical numbers
python scripts/reproduce_results.py

# Regenerate all 5 paper figures into figures_out/
python -m src.figures.make_all --results-dir results --out-dir figures_out
```
If raw per-scene/per-clip archives are present locally, pass `--raw-exp1`, `--raw-exp2`, and `--raw-exp5` (or set `RAW_EXP1_JSON`, `RAW_EXP2_JSON`, `RAW_EXP5_JSON`) to re-run the 10,000-resample bootstrap and statistical tests directly on per-unit records and verify every metric matches `results/*.json` within bootstrap noise.

### Full Experiment Pipelines
Each experiment has a single end-to-end shell entry point (render -> infer -> analyse -> figures), configurable via `configs/expN.yaml` and environment variables (`DATA_ROOT`, `OUT_ROOT`, `BLENDER_PYTHON`, `ENV_PYTHON`):
```bash
bash scripts/run_exp1.sh   # Cast-shadow lighting (12 rooms x 10 conditions, 11 models)
bash scripts/run_exp2.sh   # Shadow-vs.-size 4x5 factorial grid (4 worlds, 52 layouts, 14 models)
bash scripts/run_exp3.sh   # Moving light, stationary ball (24 layouts, pure + orbiting, 14 models)
bash scripts/run_exp4.sh   # SUN397 rotation + 10k fine-tuning + 40 footprints/craters (18 checkpoints)
bash scripts/run_exp5.sh   # 4 calibrated corridors + 6-stage realism ladder (6 models)
```
Cluster-agnostic SLURM templates are provided in `scripts/slurm/` (`render.sbatch`, `infer.sbatch`, `finetune_exp4.sbatch`).

---

## Hardware & Expected Runtimes

All experiments were run on **AMD Instinct MI210 (64 GB, ROCm 7.0)** GPU nodes for inference/fine-tuning and **AMD EPYC 9334 32-core** CPU nodes for Blender 4.3 Cycles rendering.

| Experiment | Stimulus Rendering (Cycles CPU, 32 cores) | Model Inference / Fine-Tuning (1x MI210 64 GB GPU) |
|---|---|---|
| Exp 1 (12 rooms x 10 conditions, 11 models) | ~2.5 h (64 spp, 512x512) | ~1.5 h total (~0.5 h Marigold ens=10 x 3 seeds) |
| Exp 2 (4 worlds x 52 layouts x 4x5 grid, 14 models) | ~6.0 h (28 spp, 512x384, 16-frame clips) | ~9.5 h total (DepthCrafter & Marigold dominate) |
| Exp 3 (24 layouts, pure + orbiting, 14 models) | ~1.5 h (48 spp, 16-frame clips) | ~2.0 h total |
| Exp 4 (SUN397 zero-shot + 9x 10k FT + 40 relief scenes) | ~3.0 h (40 spp, Cam A + Cam B + crops) | ~11.0 h total (9 equal-step 10k FT runs + 18 relief sweeps) |
| Exp 5 (4 corridors + 6-stage ladder, 6 models) | ~0.2 h (64 spp, 768x512) | ~0.1 h total |
| Smoke test (`scripts/smoke_test.sh`, CPU only) | ~0.3 min (5 scenes, 8 spp, 256x192 to 384x256) | ~0.3 min (2 models on CPU) |

---

## Human Study (`survey/`)

The `survey/` directory contains the complete static source for **Survey v4** (`index.html`, `design_v4.json`, `design_v4.js`, stimulus assets, `ANALYSIS_PLAN_V4.md`, `analyze_survey_v4.py`, and `test_survey_v4_e2e.py`):
- **Part 1 (required, ~4-5 min):** 35 trials (2 practice + 30 main across the 6-stage ladder + 3 blank-grey catch trials).
- **Part 2 (optional, ~2 min):** 28 trials (2 practice + 24 balanced footprint/crater trials + 2 oblique catch trials).
- **Privacy:** No participant data or identifying names are included in this repository.

---

## Licenses

- **Source code:** MIT License ([LICENSE](LICENSE)).
- **Original results tables, configurations, documentation, and procedural survey assets:** Creative Commons Attribution 4.0 International ([LICENSE-DATA](LICENSE-DATA)).
- **Third-party models, Blender 4.3, and SUN397:** See [THIRD_PARTY.md](THIRD_PARTY.md) for exact licenses and redistribution terms.
