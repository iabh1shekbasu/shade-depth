# SHADE: 3D Physics or 2D Shortcuts? Probing Human Perceptual Priors in Monocular Depth Models

**SHADE** (**SH**adows, heuristics **A**nd **D**epth **E**stimation): code and reproducibility repository for CV8508.  
**Authors:** Arina Kharlamova, Guoran Hu, Abhishek Basu  
**Code Repository:** https://github.com/iabh1shekbasu/shade-depth  
**Project Website:** https://abasu.ai/CV8505-Project-Results/  
**Human Study (Survey v4):** https://incandescent-hotteok-387c0c.netlify.app/

Development pilots are not included.

---

## Overview & Hypotheses

Do modern monocular depth, video depth, and surface-normal models internalize genuine 3D lighting and geometry physics, or do they rely on 2D image-plane shortcuts? Across **21 checkpoints** spanning relative monocular depth, metric monocular depth, diffusion depth, video depth, surface normals, diffusion normals, and rotation-consistent fine-tuned checkpoints, we evaluate **five Blender 4.3 Cycles + real-photograph experiments** and a companion human psychophysics benchmark (`Survey v4`):

- **H1 (Cast-shadow depth pull, Experiment 1):** *All 11 tested depth models shift predicted object depth toward a floor cast shadow relative to a shadow-free room, and once pose-matched non-shadow room lighting is subtracted (`S1 - N2`), metric 3D models show the largest pure cast-shadow pull while relative models derive roughly half to three-quarters of their raw shadow slope from local floor-bounce and shading cues on the ball itself.*
  - 12 procedural Cycles rooms x 10 lighting conditions (`S1, S2a, S2b, S2c, S3_hard, S3_med, S3_soft, N1, N2, L`) across 11 single-frame models.
  - Pure cast-shadow pull `w_s(S1 - N2)`: `Depth Pro +0.856 [+0.771, +0.941]`, `ZoeDepth +0.792 [+0.631, +0.958]`, `MoGe-2 +0.757 [+0.719, +0.794]`, `Metric3D v2 +0.539 [+0.446, +0.633]`, `Marigold (3 seeds) +0.460 [+0.274, +0.627]`, and relative models `+0.240` (`DA-V2-Large`) to `+0.650` (`DA-V2-Small`). In `N2` (no cast shadow, identical directional lighting), relative `DA-V2`/`DA3` models show large slopes (`+0.486` to `+0.760`, `43-75%` of 1D `S1` slope) vs `+0.013` to `+0.183` for metric and diffusion models.
- **H2 (Light-from-above prior, rotation fine-tuning, and 3D surface relief, Experiment 4):** *Depth and surface-normal models lock their light-from-above shading prior to the top of the 2D image frame even after equal-budget rotation fine-tuning up to 335M parameters, while oblique viewing angles sharply suppress convex/concave footprint flips, with 75% of that rescue coming from local oblique surface geometry and 25% from horizon context.*
  - Zero-shot rotated SUN397 photo test (30 test photos: 15 indoor + 15 outdoor; 7 models + 16-px room-blur control with gravity share `0.01-0.15`).
  - Equal-step rotation fine-tuning (`6,141` train / `400` val / `30` test SUN397 photos; `3 DA-V2 sizes x 3 seeds = 9 runs` at matched `10,000` steps): global `180 deg` error drops `-55%` to `-62%`, yet `0/9` runs pass the `90 deg` crossover bar (pooled circular `180 deg` shift `Small -12.81 deg`, `Base -8.68 deg`, `Large +0.74 deg`).
  - 40 Cycles 3D footprint & crater scenes across 4 materials (`sand, plaster, mud, snow`) and 18 checkpoints: across the 10 sphere-passing baseline models, mean `180 deg` flip rate drops from **Cam A `48.6%`** to **Cropped Cam B (no horizon) `33.6%`** (`-15.0 pp`, `75.0%` of rescue) to **Full Cam B `28.6%`** (`-5.0 pp`, `25.0%` of rescue).
- **H3 (Shadow-vs.-size cue combination across 3D worlds, Experiment 2):** *Every tested depth model combines cast-shadow recession (`bA > 0`) against opposing size growth (`bB < 0`) in a clean 2x2 factorial design, and 12 of 14 models change their shadow weight significantly across 3D environments after Holm-Bonferroni correction, showing that cue weights are scene-dependent rather than governed by one universal 3D rule.*
  - 52 layouts across 4 Cycles worlds (`E1 Kersten Room 20`, `E2 Open Lawn 12`, `E3 Open Wood Plank 12`, `E4 Granite Cobblestone 8`), clean `4 x 5` grid (`v in {0, 0.2, 0.5, 1.0}`, `lam in {-1, 0, +0.5, +1.0, +1.5}`), 14 depth models.
  - All `14/14` models have `bA > 0` (`MoGe-2 +0.094` to `DA3-Large +1.020`) and `bB < 0` (`-0.100` to `-0.371`); `12/14` survive Holm-Bonferroni on `bA` (`p_holm <= 0.0186`). Threshold-crossing diagnostic confirms high no-cue crossing (`DA-V2-Large 54.8%`, `MoGe-2 79.8%`, `Depth Pro 80.8%`), while adding a moving shadow under opposing size growth raises crossings (`DA-V2-Large 17.3% -> 99.0%`, `ZoeDepth 14.4% -> 56.7%`).
- **Experiment 3 (Moving light, stationary ball):** *Temporal attention in video depth models does not solve moving-light inference better than single-frame depth models: across all 14 models on 24 Cycles layouts with pure moving cast shadows (`0/255` ball shading change, +3 reference poles), every model shows strictly positive false motion (`+8.0%` to `+79.1%`), and single-frame metric models (`Metric3D v2 +10.9%`, `MoGe-2 +14.7%`, `Depth Pro +17.2%`, full gain `G = 1.06-1.10`) outperform `VDA-Large (+20.6%, G = 0.833)` and `VDA-Small (+25.9%, G = 0.657)` while `DepthCrafter (+8.0%)` has halved real-motion gain (`G = 0.488`).* Static repeated-frame drift is `<= 0.0022`.
- **Experiment 5 (Calibrated corridor size scaling and contact-shadow grounding):** *In 4 calibrated 3D Cycles corridors (`R_GT = 1.901`), floating spheres collapse toward equal predicted depth, while adding ray-traced contact shadows restores five of six models (`Depth Pro 1.504 -> 1.941`, `MoGe-2 1.298 -> 1.855`, `DA3-Large 1.285 -> 1.822`, `Metric3D v2 1.513 -> 1.808`, `DA3-Mono-Large 1.248 -> 2.022`) to within `6.4%` (`+6.3%` at 1 decimal place) of physical scaling (`ZoeDepth 1.129 -> 1.507`), and along the 6-stage realism ladder (`R_GT = 1.902` / `+90.2%`) `Blank` and `Scrambled` controls stay near zero for `Depth Pro` and `MoGe-2`.* Companion human study (`Survey v4`) data collection is ongoing (`N = 0`).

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
