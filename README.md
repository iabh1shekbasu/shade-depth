# SHADE: 3D Physics or 2D Shortcuts? Probing Human Perceptual Priors in Monocular Depth Models

**SHADE** (**SH**adows, heuristics **A**nd **D**epth **E**stimation): code and reproducibility repository for CV8508.  
**Authors:** Arina Kharlamova, Guoran Hu, Abhishek Basu  
**Code Repository:** https://github.com/iabh1shekbasu/shade-depth  
**Project Website:** https://abasu.ai/CV8505-Project-Results/  
**Human Study (Survey v5):** https://incandescent-hotteok-387c0c.netlify.app/  
**Experiment Numbering Reference:** [docs/EXPERIMENT_NUMBERING.md](docs/EXPERIMENT_NUMBERING.md)

---

## Overview

A single image does not fix depth, so every monocular depth model has to rely on visual assumptions. People rely on three well-known priors for the same task: a cast shadow anchors where an object sits, light is assumed to come from above, and a farther object should subtend a smaller retinal image. SHADE asks whether depth models use these cues according to 3D scene geometry or through 2D image shortcuts.

We translate five classic perceptual experiments into physically natural, path-traced tests grouped by three hypotheses:

- **H1 (Experiments 1 and 2):** Models use cast shadows like people, but some get the effect from shading on the object instead. Evidence comes from the shadow-off control (`N2`), where Depth Anything models get 43 to 75% of the raw effect from shading on the ball, confirmed by the fully lit room (`N1`).
- **H2 (Experiments 3 and 4):** Models rely on 2D light-from-above and stationary-light assumptions rather than recovering global scene lighting or separating light motion from object motion.
- **H3 (Experiment 5):** Models combine cast-shadow and retinal-size cues in the expected directions, while cue weights vary across 3D environments.

All synthetic scenes are path traced in Blender 4.3 Cycles with exact pixel-level ground-truth depth. Experiment 3 also includes rotation fine-tuning on ordinary SUN397 photographs. Across the five experiments we evaluate **21 checkpoints** from five families: relative depth, metric depth, diffusion depth, video depth, and surface normals.

| Experiment | Hypothesis | Question | Main result |
|---|---|---|---|
| **1. Cast shadows** (12 rooms, 9 natural conditions, 2,700 posed PNGs + 60 empty BGs, 11 models) | **H1** | Does a cast shadow pull the ball once shading on the ball is controlled? | All 11 models follow the cast shadow (Depth Pro `+0.856 [0.771, 0.941]`). Under the shadow-off control (`N2`), Depth Anything models retain 43 to 75% of the effect from shading on the ball alone, confirmed by the fully lit room (`N1`). |
| **2. Corridors** (4 rendered corridors at 768x768, shadow off vs shadow on, 6 models) | **H1** | Do contact shadows restore physical distance ratios (`R_GT = 1.901`) in calibrated corridors? | Under shadow off (the same control as Exp 1 `N2`), constancy ranges from 14.3% to 57.0% of truth (Thouless 0.188 to 0.645). Turning shadows on raises 5 of 6 models to 89.7 to 113.4% of truth (Thouless 0.922 to 1.096; Depth Pro `1.504 -> 1.941`). |
| **3. Light from above** (40 rendered footprints and craters, 18 checkpoints + ordinary SUN397 rotation fine-tuning on 3 DA-V2 models) | **H2** | Is the light-from-above prior tied to the 2D image frame, and what restores polarity in angled views? | Overhead 24-direction sweeps peak near top light (`phi0` within 15 deg of 0 deg; `DA-V2-Large` 90.0% bump at 0 deg vs 10.0% at 180 deg, 80.0% 180-deg flip). On upright angled views (front light `az=0` vs behind `az=180`), flips drop from 48.6% to 20.5% across 10 sphere-passing baseline models; 97.3% of that rescue comes from local oblique surface tilt and 2.7% from the horizon. Rotation fine-tuning cuts upside-down SUN397 error by 55 to 62%. |
| **4. Moving light** (24 layouts, orbiting sun with 3 static poles vs bare floor, 14 models) | **H2** | Does an orbiting sun over a still ball induce illusory depth motion when static poles anchor the room? | Signed drift normalized by real-motion gain `G` spans `-24.4%` (`DA3-Mono-Large`) to `+78.9%` (`ZoeDepth`): 7 positive, 4 near zero (`Metric3D v2`, `DA-V2-Large`, `Depth Pro`, `VDA-Large`), and 3 negative (`MoGe-2`, `DA-V2-Base`, `DA3-Mono-Large`). Video models average `+18.1%` signed (`20.4%` mean abs) vs `+18.0%` (`30.9%` mean abs) for single-frame models. Reference poles reduce positive drift in 14 of 14 models. |
| **5. Shadow vs size** (4 worlds, 52 layouts, 2,184 clips, 14 models) | **H3** | How do models weigh a receding cast shadow against growing retinal size across four 3D worlds? | All 14 models follow both cues in the expected directions (`bA > 0`, `bB < 0`), while the shadow weight `bA` varies significantly with the floor environment in 12 of 14 models after Holm-Bonferroni correction. |

A matched online human study (**Survey v5**) pairs **Part 1** with Experiment 2 (the 4 corridors, shadow off vs shadow on) and **Part 2** with Experiment 3 (overhead upright/180-deg turns and upright angled front-vs-behind views). Survey v5 uses the locked protocol in [survey/ANALYSIS_PLAN_V5.md](survey/ANALYSIS_PLAN_V5.md) (target `N >= 20`). Experiments 1 and 5 have no matched human study.

All final numbers, 95% bootstrap confidence intervals, and full model tables live in [docs/FINAL_RESULTS.md](docs/FINAL_RESULTS.md).

---

## Metric Grounding

Every primary metric follows standard psychophysical and monocular-depth evaluation conventions:

- **Perturbation slopes and factorial cue weights (Experiments 1 and 5):** Linear cue-perturbation weights follow the perturbation-analysis framework of Young, Landy & Maloney (1993, https://doi.org/10.1016/0042-6989(93)90228-O) and Landy, Maloney, Johnston & Young (1995, https://doi.org/10.1016/0042-6989(94)00176-M), paired with controlled cue-conflict probing (Geirhos et al., 2019, https://doi.org/10.48550/arXiv.1811.12231).
- **Constancy ratios (Experiment 2):** We report both the linear Brunswik ratio (`(R - 1) / (R_GT - 1)`, expressed as `% of truth`) and the logarithmic Thouless ratio (`ln(R) / ln(1.901)`) following Thouless (1931, https://doi.org/10.1111/j.2044-8295.1931.tb00597.x) and Elner & Wright (2014, https://doi.org/10.1007/s10055-014-0257-x).
- **Light-from-above 24-direction sweep and bump share (Experiment 3):** Cosine preferred light direction (`phi0`), bump-answer share per bright-side direction, and inversion flip rate follow Ramachandran (1988, https://doi.org/10.1038/331163a0), Howard, Bergstrom & Ohmi (1990, https://doi.org/10.1068/p190523), Sun & Perona (1998, https://doi.org/10.1038/630), and Barnett-Cowan, Ernst & Bulthoff (2018, https://doi.org/10.1038/s41598-018-33625-2).
- **Moving shadows and ball motion (Experiments 4 and 5):** Stationary-object illusory motion under cast-shadow and lighting motion follows Kersten, Knill, Mamassian & Bulthoff (1996, https://doi.org/10.1038/379031a0) and Kersten, Mamassian & Knill (1997, https://doi.org/10.1068/p260171).
- **Monocular depth alignment and cue probing (Experiments 1 to 5):** Scale-and-shift disparity alignment follows Ranftl et al. (2022, https://doi.org/10.1109/TPAMI.2020.3019967), and depth-model cue probing follows van Dijk & de Croon (2019, https://doi.org/10.1109/ICCV.2019.00227), Danier et al. (2025, https://doi.org/10.1109/CVPR52734.2025.01867), and Nugent et al. (2025, https://doi.org/10.48550/arXiv.2507.00981).

---

## Repository Layout

```text
shade-depth/
├── README.md
├── CHANGELOG.md
├── THIRD_PARTY.md
├── environment.yml
├── requirements.txt
├── make_submission.sh            # Builds the Dec 15 submission zip
├── configs/                      # One YAML config per experiment + SUN397 split manifests
├── docs/
│   ├── EXPERIMENT_NUMBERING.md   # Presentation numbering and read-only archive folder mapping
│   ├── FINAL_RESULTS.md          # Complete final tables for Exps 1-5
│   ├── DESIGN_DECISIONS.md       # Methodological choices for Exps 1-5 and Survey v5
│   ├── MODEL_TABLE.md            # Complete 21-checkpoint roster and output conversions
│   ├── METHODS.md                # Alignment, readout formulas, and statistical testing
│   └── paper_update_notes.md     # Guide for team updates to paper prose
├── notebooks/explain/            # 6 executable CPU teaching notebooks (00_index + 01..05) + HTML
├── src/
│   ├── config.py
│   ├── rendering/                # Blender 4.3 Cycles renderers (exp1..exp5 + pbr_library)
│   ├── models/                   # 21-checkpoint model registry and wrappers
│   ├── measure/                  # Alignment and experiment metrics (exp1..exp5)
│   ├── stats/                    # Percentile bootstrap (10,000 resamples) and Holm-Bonferroni
│   └── figures/                  # Summary figure scripts (fig1..fig5 + make_all)
├── scripts/
│   ├── build_final_results.py    # Builds results/*_final.json and results/csv/*_final.csv
│   ├── reproduce_main.sh         # CPU reproduction of Exps 1-5 from shade_eval_bundle
│   ├── reproduce_results.py      # Validates final JSON tables and regenerates CSV tables
│   ├── smoke_test.sh             # Fresh-clone Cycles + model inference smoke test
│   ├── infer.py                  # Unified model inference across Exps 1-5
│   ├── analyze_exp1..5.py        # Per-experiment analysis scripts
│   ├── finetune_exp3.py          # 10,000-step rotation self-distillation on ordinary SUN397
│   ├── download_models.py        # Downloads the 21 checkpoints
│   ├── download_sun397.py        # Rebuilds SUN397 splits locally by photo ID
│   ├── run_exp1..5.sh            # End-to-end render -> infer -> analyze -> figure scripts
│   └── slurm/                    # Parameterized SLURM templates
├── results/                      # Final JSON tables (*_final.json) and CSV tables (results/csv/)
└── survey/                       # Survey v5 analysis plan (ANALYSIS_PLAN_V5.md) and scripts
```

---

## Setup

### 1. Python Inference and Analysis Environment
```bash
conda env create -f environment.yml
conda activate shade-depth
```

### 2. Blender 4.3 Rendering Environment (Separate)
Install Blender 4.3.0 (`bpy`) in an isolated Python 3.11 environment so its bundled OpenColorIO and OpenImageIO libraries do not conflict with PyTorch:
```bash
conda create -n cv8508-blender python=3.11 -y
conda activate cv8508-blender
pip install bpy==4.3.0 numpy==1.26.4 scipy==1.14.1 Pillow==13.0.0
```
If running on headless Linux without system X11 libraries, set `BLENDER_X11_LIBS=/path/to/libX11_dir` before invoking renderers.

### 3. Download Models and SUN397 Splits (Optional for Full GPU Re-runs)
No model weights or SUN397 photos are committed to this repository.
```bash
python scripts/download_models.py --models all
python scripts/download_sun397.py --out data/sun397
```

---

## Reproducing Results

### Level (a): CPU-Only Reproduction (Under 2 Minutes, No GPU or Blender)
Unpack `shade_eval_bundle_v1.tar.gz` into `data/` (or set `SHADE_DATA_DIR`), then run:
```bash
SHADE_DATA_DIR=data bash scripts/reproduce_main.sh
```
This recomputes all five experiments from raw per-room, per-corridor, per-scene, and per-layout measurements, checks parity against `results/*_final.json`, regenerates all CSV tables in `results/csv/`, and writes all five summary figures.

### Level (b): Fresh-Clone End-to-End Smoke Test (Cycles + Live Model Inference)
```bash
BLENDER_PYTHON=/path/to/blender_env/bin/python ENV_PYTHON=/path/to/env/bin/python bash scripts/smoke_test.sh
```

### Level (c): Full Per-Experiment Pipelines (GPU + Blender 4.3)
Run `bash scripts/run_exp1.sh` through `bash scripts/run_exp5.sh` (or submit `scripts/slurm/render.sbatch`, `scripts/slurm/infer.sbatch`, and `scripts/slurm/finetune_exp3.sbatch`).
