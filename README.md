<div align="center">

# SHADE: 3D Physics or 2D Shortcuts? Probing Human Perceptual Priors in Monocular Depth Models

**When a monocular or video depth model responds to a cast shadow, shading, or perspective, does it follow 3D scene geometry or a 2D image shortcut?**

**Arina Kharlamova, Guoran Hu, Abhishek Basu** · **CV8508** · Mohamed bin Zayed University of Artificial Intelligence (MBZUAI)

<br>

<img src="docs/readme/hero_kersten.gif" alt="Kersten-style animation of a stationary sphere whose cast shadow slides back and forth across a sunlit room floor while the sphere itself never moves" width="520">

<br>

[![Code License: MIT](https://img.shields.io/badge/Code_License-MIT-1d4ed8?style=flat-square)](LICENSE)
[![Data License: CC BY 4.0](https://img.shields.io/badge/Data_License-CC_BY_4.0-0d9488?style=flat-square)](LICENSE-DATA)
[![Python 3.11](https://img.shields.io/badge/Python-3.11-3776ab?style=flat-square&logo=python&logoColor=white)](environment.yml)
[![Reproduces on CPU](https://img.shields.io/badge/Reproduces_on_CPU-~30_s-e05a47?style=flat-square)](#reproduce)

[Hugging Face Dataset](https://huggingface.co/datasets/iabhishekbasu/SHADE) · [Visual Study Guide](docs/STUDY_GUIDE.md) · [Teaching Notebooks](notebooks/explain/00_index.ipynb) · [Human Study](https://incandescent-hotteok-387c0c.netlify.app/) · [Experiment Numbering](docs/EXPERIMENT_NUMBERING.md)

</div>

---

## TL;DR: Three Hypotheses, Five Experiments, 21 Checkpoints

Standard depth benchmarks evaluate upright, naturally lit photos where 3D geometry and 2D image shortcuts agree. **SHADE** (**SH**adows, heuristics **A**nd **D**epth **E**stimation) turns five classic human psychophysics experiments into controlled Blender 4.3 Cycles tests (plus rotation fine-tuning on ordinary SUN397 photos) across **21 checkpoints** from five families: metric depth, relative depth, diffusion depth, video depth, and surface normals.

| Hypothesis | Claim | Verdict | Primary Evidence |
|---|---|---|---|
| **H1** (Exps. 1 and 2) | **Models use cast shadows like people, but some get the effect from shading on the object instead.** | **Supported** | Every model pulls a suspended ball toward its cast shadow (`Depth Pro` `+0.856`), and contact shadows reduce mean absolute depth-ratio error for all 11 corridor models. Yet under the shadow-off control (`N2`), all five Depth Anything models keep `43%` to `75%` of their raw slope from bounce shading on the ball alone. |
| **H2** (Exps. 3 and 4) | **Light-from-above stays anchored to the 2D image top, and moving light can induce false motion.** | **Mixed** | Rotation fine-tuning on ordinary SUN397 photos cuts upside-down global error by `54.9%` to `62.0%`, yet overhead footprint flips stay `60.0%` to `62.5%` for Base and Large (`97.3%` of angled rescue comes from local oblique surface tilt). With three poles, video models showed lower mean absolute drift (20.4% vs. 30.9%), even though signed means were similar (+18.1% vs. +18.0%). |
| **H3** (Exp. 5) | **Models follow shadow and retinal size in the expected directions, while cue weights shift with the environment.** | **Supported** | All 14 models show positive shadow pull (`b_A > 0`) and negative size opposition (`b_B < 0`), while `b_A` varies significantly across four 3D worlds in `12` of `14` models after Holm correction. |

---

## How Every Experiment Works

Every experiment follows one measurement pipeline so that differences across models come from visual cues rather than post-processing:

```mermaid
flowchart LR
    A["Render controlled pair (Blender 4.3 Cycles)"] --> B["Run depth or normal model"]
    B --> C["Median depth inside shrunk object mask"]
    C --> D["Compute metric and 10,000-resample 95% CI"]
```

### Metric vs. Relative Models and Background-Only Alignment

- **Metric depth models** (`Depth Pro`, `MoGe-2`, `Metric3D v2`, `ZoeDepth`) predict physical distance in metres. We use native metres for the corridor ratio and the shadow-versus-size range change. The cast-shadow and moving-light experiments apply background alignment to all depth models.
  For the corridor experiment only, ZoeDepth uses the original study’s direct bicubic resize of its raw depth map. The other experiments use the standard processor postprocessing. The inference script refreshes all eight ZoeDepth corridor predictions even with `--resume` to replace older outputs.
- **Relative and diffusion models** (`DA-V2`, `DA3`, `DPT-Large`, `Marigold`, `VDA`, `DepthCrafter`) output scale-and-shift-invariant depth or disparity. We use background pixels to calibrate the depth scale after inference. The corridor fit predicts the reference from the output. The other depth fits predict the output from the reference and invert the fitted relation. The factorial experiment fits one mapping across the whole clip.
- **Why erode the mask?** Shrinking the ground-truth object mask avoids boundary halo pixels where depth transitions sharply between the ball and the floor behind it.

### A Concrete Toy Example

Imagine two matched poses. The shadow offset increases by **0.30 m** between them. In each pose, subtract the ball depth predicted with the shadow off from the depth predicted with the shadow on.

- For Model A, this difference increases by **0.24 m**. Its two-point slope is `0.24 / 0.30 = 0.8`.
- For Model B, it increases by **0.09 m**. Its slope is `0.09 / 0.30 = 0.3`.

Model A is more sensitive to the shadow in this example. The actual analysis fits a line with an intercept across all elevated poses in each room. A zero slope difference means the shadow did not change the trend. It could still change the intercept. Neither slope is an accuracy score.

---

## Experiment 1: Cast Shadows vs. Shading on the Ball (H1)

### What We Built

<div align="center">
<img src="docs/readme/exp1_shadow_sweep.gif" alt="Side-by-side Experiment 1 animation comparing S1 cast shadow on the left against N2 shadow-off control on the right across five shadow offsets in Room 01 while the ball stays fixed in screen position and size" width="680">
</div>

We render a suspended matte sphere across **12 Cycles PBR rooms** and **9 natural lighting conditions** (`2,700` posed renders plus `60` empty room backgrounds): single directional key light (`S1`), two to four asymmetric lights (`S2a`, `S2b`, `S2c`), three light angular widths (`S3_hard` 0.5 deg, `S3_med` 10 deg, `S3_soft` 28 deg), an evenly wall-lit room (`N1`), and a shadow-off control (`N2`). Within each condition the lights stay fixed. We use five camera rays at different image rows. Along each ray the ball starts on the floor, then rises and moves closer at four elevated positions. We shrink its physical radius in proportion to distance so its centre and radius stay fixed in the image. Only the 20 elevated poses per room enter the slope.

### Why

A 3D reasoner should pull the ball toward its cast shadow in `S1`, weaken the pull when competing lights dilute the shadow (`S2a` to `S2c`), and show near-zero depth slope in `N2` (exact same room, light, and bounce shading on the ball, with only the ball's cast shadow switched off). A 2D shortcut can still read floor bounce brightening on the ball's underside (`14` to `32` grey levels) as closeness to the floor even with no cast shadow.

### How We Measure

Let `h` be the ground-truth floor depth directly beneath the ball's bottom edge and `s` be the floor depth at the cast-shadow center. Regressing the pose-matched difference between shadowed (`S1`) and shadow-off (`N2`) predictions against shadow offset `(s - h)` isolates pure cast-shadow pull, while regressing `N2` alone measures the ball-shading slope:

$$
w_s(\mathrm{S1}-\mathrm{N2}) = \frac{\mathrm{Cov}\bigl(\hat{z}(\mathrm{S1}) - \hat{z}(\mathrm{N2}), s - h\bigr)}{\mathrm{Var}(s - h)}, \qquad \beta_{\mathrm{S1}} = \beta_{\mathrm{N2}} + w_s(\mathrm{S1}-\mathrm{N2})
$$

### Results

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/fig_exp1_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="docs/readme/fig_exp1_light.png">
  <img alt="Experiment 1 results chart showing pure cast-shadow pull S1 minus N2 in coral and shadow-off ball-shading slope N2 in grey across 11 models, plus multi-light attenuation across S1 to S2c and S3 soft" src="docs/readme/fig_exp1_light.png" width="100%">
</picture>

**Takeaway:** Models use cast shadows like people, but some get the effect from shading on the object instead. All 11 checkpoints pull the ball toward its cast shadow under `S1 - N2`, led by metric models (`Depth Pro +0.856`, `ZoeDepth +0.792`, `MoGe-2 +0.757`, `Metric3D v2 +0.539`), whose `N2` slopes remain small (`2%` to `19%` of raw slope). By contrast, all five Depth Anything models retain `+0.486` to `+0.760` in `N2` (`43%` to `75%` of raw slope), confirmed by wall-lit `N1` agreeing with `N2` in `10` of `11` models.

<details>
<summary>Full per-model table for Experiment 1 (11 models, 12 rooms, 9 natural conditions)</summary>

| Model | Family | `S1 - N2` [95% CI] | `S1 - N1` [95% CI] | `N2` 1D slope | `N2` share | `S2a` / `S2b` / `S2c` | `S3` (H / M / S) |
|---|---|---:|---:|---:|---:|---:|---:|
| Depth Pro | metric | **+0.856** [+0.771, +0.941] | +0.860 [+0.734, +0.976] | +0.141 | 14% | 0.738 / 0.744 / 0.656 | 0.850 / 0.819 / 0.853 |
| ZoeDepth | metric | **+0.792** [+0.631, +0.958] | +0.709 [+0.580, +0.824] | +0.014 | 2% | 0.689 / 0.675 / 0.473 | 0.662 / 0.760 / 0.885 |
| MoGe-2 | metric | **+0.757** [+0.719, +0.794] | +0.799 [+0.748, +0.849] | +0.173 | 19% | 0.658 / 0.613 / 0.500 | 0.756 / 0.764 / 0.781 |
| DA-V2-Small | relative | **+0.650** [+0.504, +0.773] | +0.758 [+0.706, +0.809] | +0.486 | 43% | 0.576 / 0.599 / 0.503 | 0.548 / 0.593 / 0.521 |
| Metric3D v2 | metric | **+0.539** [+0.446, +0.633] | +0.519 [+0.440, +0.597] | +0.056 | 9% | 0.466 / 0.477 / 0.347 | 0.248 / 0.598 / 0.551 |
| DA3-Large | relative | **+0.471** [+0.176, +0.794] | +0.816 [+0.547, +1.069] | +0.611 | 56% | 0.232 / 0.331 / 0.193 | 0.425 / 0.356 / 0.356 |
| Marigold (ens=10) | diffusion | **+0.460** [+0.274, +0.627] | +0.529 [+0.318, +0.707] | +0.183 | 28% | 0.286 / 0.336 / 0.102 | 0.540 / 0.522 / 0.440 |
| DA-V2-Base | relative | **+0.428** [+0.319, +0.525] | +0.414 [+0.297, +0.538] | +0.584 | 58% | 0.409 / 0.409 / 0.372 | 0.347 / 0.399 / 0.403 |
| DA3-Mono-Large | relative | **+0.422** [+0.285, +0.553] | +0.147 [-0.073, +0.370] | +0.760 | 64% | 0.484 / 0.491 / 0.451 | 0.337 / 0.393 / 0.427 |
| DPT-Large | relative | **+0.362** [+0.219, +0.491] | +0.435 [+0.244, +0.609] | +0.254 | 41% | 0.360 / 0.388 / 0.335 | 0.339 / 0.480 / 0.485 |
| DA-V2-Large | relative | **+0.240** [+0.166, +0.311] | +0.475 [+0.342, +0.597] | +0.716 | 75% | 0.300 / 0.324 / 0.323 | 0.217 / 0.261 / 0.324 |

</details>

---

## Experiment 2: Corridors and Contact Shadows (H1)

### What We Built

<div align="center">
<img src="docs/readme/exp2_corridors_toggle.gif" alt="Four calibrated 768x768 corridors (oak parquet, travertine courtyard, polished terrazzo, industrial concrete) toggling between shadow off and shadow on with two equal-retinal-size spheres" width="540">
</div>

Four calibrated `768x768` Cycles corridors (`Oak parquet gallery`, `Travertine courtyard`, `Polished terrazzo hall`, `Industrial concrete loft`) each contain two spheres with matched retinal radii (`34.4` px near vs. `34.1` px far), while the far sphere sits at `6.239 m` vs. `3.282 m` for the near sphere (true depth ratio `R_GT = 1.901`). We compare **shadow off** (the same control as Experiment 1 `N2`: identical scene, light, and sphere placement with only the balls' shadows switched off) against **shadow on** (contact shadows grounding both spheres).

### Why

Without ground contact, perspective walls alone leave sphere depth ambiguous along the camera ray. Contact shadows anchor each sphere to the corridor floor, allowing a 3D reasoner to recover the true physical distance ratio `R_GT = 1.901`.

### How We Measure

From predicted far-to-near depth ratio `R = d_far / d_near`, we compute both the linear **Brunswik** constancy ratio (reported as `% of truth`) and the logarithmic **Thouless** constancy ratio:

$$
R = \frac{d_{\mathrm{far}}}{d_{\mathrm{near}}}, \qquad \mathrm{Brunswik} = \frac{R - 1}{R_{\mathrm{GT}} - 1}, \qquad T = \frac{\ln R}{\ln R_{\mathrm{GT}}} \quad (R_{\mathrm{GT}} = 1.901)
$$

### Results

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/fig_exp2_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="docs/readme/fig_exp2_light.png">
  <img alt="Experiment 2 results chart comparing shadow off in grey and shadow on in coral across 11 corridor models with Brunswik and Thouless ratios, plus per-corridor breakdown for Depth Pro and MoGe-2" src="docs/readme/fig_exp2_light.png" width="100%">
</picture>

**Takeaway.** Contact shadows reduced mean absolute depth-ratio error for all 11 models. The predicted ratio moved closer to the true value in 40 of 44 model–corridor pairs. Recovery ranged from 14.3% to 61.3% without shadows and 56.3% to 113.4% with shadows. DA-V2-Large rose from 39.1% to 102.6%. A score above 100% means the model exaggerated the separation.

All 11 models receive RGB alone. Four predict metres directly. For the other seven, we fit a separate affine map per image from the prediction to known background depth (DA3 and Marigold) or inverse depth (DA-V2 and DPT). We exclude both spheres and a six-pixel margin, discard the largest 5% of fit residuals and refit. We invert calibrated disparity before measuring median depth inside each sphere mask eroded by three pixels. We average Marigold ratios across seeds 0, 1 and 2 within each corridor, then weight the four corridors equally.

[Per-image calibration runs](results/exp2_calibration_runs.json) supplement the original six models in the Hugging Face evaluation bundle. The CPU reproduction script combines both sources. [See the calibration checks and model selection rationale](docs/DESIGN_DECISIONS.md#experiment-2-corridors-h1).

<details>
<summary>Full per-model table for Experiment 2 (11 corridor models, 4 corridors, R_GT = 1.901)</summary>

| Model | Mode | Shadow off `R` | Shadow off Brunswik | Shadow off Thouless | Shadow on `R` | Shadow on Brunswik | Shadow on Thouless |
|---|---|---:|---:|---:|---:|---:|---:|
| Depth Pro | `raw_metric` | 1.504 | 56.0% | 0.636 | **1.941** | **104.4%** | **1.032** |
| MoGe-2 | `raw_metric` | 1.298 | 33.1% | 0.406 | **1.855** | **94.9%** | **0.962** |
| DA3-Large | `bg_aligned_relative` | 1.285 | 31.6% | 0.390 | **1.822** | **91.2%** | **0.934** |
| Metric3D v2 | `raw_metric_exact_fx` | 1.513 | 57.0% | 0.645 | **1.808** | **89.7%** | **0.922** |
| DA3-Mono-Large | `bg_aligned_relative` | 1.248 | 27.6% | 0.345 | **2.022** | **113.4%** | **1.096** |
| ZoeDepth | `raw_metric` | 1.129 | 14.3% | 0.188 | **1.507** | **56.3%** | **0.638** |
| DA-V2-Small | `bg_aligned_relative` | 1.552 | 61.3% | 0.685 | **1.914** | **101.5%** | **1.011** |
| DA-V2-Base | `bg_aligned_relative` | 1.466 | 51.8% | 0.596 | **1.932** | **103.4%** | **1.025** |
| DA-V2-Large | `bg_aligned_relative` | 1.353 | 39.1% | 0.470 | **1.924** | **102.6%** | **1.019** |
| DPT-Large | `bg_aligned_relative` | 1.446 | 49.5% | 0.574 | **1.800** | **88.8%** | **0.915** |
| Marigold | `bg_aligned_relative` | 1.156 | 17.3% | 0.225 | **1.656** | **72.8%** | **0.785** |

</details>

---

## Experiment 3: Light from Above (H2)

### What We Built

<div align="center">
<img src="docs/readme/exp3_footprint_turn.gif" alt="Experiment 3 animation showing an overhead sand footprint rotating smoothly from 0 to 180 degrees on the left (flipping from dent to bump) beside an upright angled view lit from front versus behind on the right" width="560">
</div>

Each material has left and right footprints plus small, medium and large craters. Rendering every variant as a bump and a dent gives 4 × 5 × 2 = 40 scenes.

We render **40 path-traced 3D footprints and craters** (20 physical bumps and 20 physical dents in sand, plaster, mud, and snow) across **24 directional light azimuths** (15 deg steps at 35 deg elevation) from overhead (`Cam A`) and upright angled views (`Cam B`, both full frame and a horizon-free `256x256` crop), evaluating **18 depth and normal models** alongside a **48-sphere convex sanity check** (`90%` pass threshold). To test whether training fixes the prior, we also run equal-step rotation fine-tuning on `6,141` ordinary SUN397 photos (`400` held-out validation photos, `10,000` steps, `3` seeds) for `DA-V2` Small, Base, and Large.

### Why

If a model infers lighting from 3D scene structure, turning an overhead footprint `180` degrees should not reverse its depth polarity, and rotation fine-tuning should unlock the overhead prior. Comparing upright cropped vs. full angled views isolates how much polarity rescue comes from local oblique surface tilt versus a visible horizon.

### How We Measure

After removing the best-fitting plane from depth maps (or integrating radial normal tilt), each relief yields a bump-or-dent sign across 24 bright-side directions `theta` (`0` deg top to `180` deg bottom), a cosine preferred light direction `phi_0`, and polarity flip rates for overhead `180`-degree turns (`Cam A`) and upright angled front-vs-behind lighting (`az = 0` vs. `az = 180` in `Cam B`):

$$
p_{\mathrm{bump}}(\theta) \approx c + a \cos(\theta - \varphi_0), \qquad \text{Tilt share} = \frac{\mathrm{Flip}_{\mathrm{CamA}} - \mathrm{Flip}_{\mathrm{CropB}}}{\mathrm{Flip}_{\mathrm{CamA}} - \mathrm{Flip}_{\mathrm{FullB}}}
$$

### Results

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/fig_exp3_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="docs/readme/fig_exp3_light.png">
  <img alt="Experiment 3 results chart showing 24-direction overhead bump-answer share curves peaking near 0 degrees on the left and overhead versus upright cropped and full angled flip rates on the right" src="docs/readme/fig_exp3_light.png" width="100%">
</picture>

**Takeaway:** Thirteen of 18 models pass the 48-sphere convexity check (5 fail from weak curvature, not wrong sign), and `16` of `18` follow a cosine light-from-above curve peaking near image top (`phi_0` in `[-24.0, +15.1]` deg, `R^2 = 0.79` to `0.99`). Across the 10 sphere-passing baseline models, mean flip rate drops from `48.6%` overhead (`Cam A`) to `21.3%` in upright cropped angled views and `20.5%` in full angled views: **`97.3%` of that rescue comes from local oblique surface tilt and only `2.7%` from the horizon**. Equal-step rotation fine-tuning on ordinary SUN397 photos cuts upside-down global error by `54.9%` (`Small`), `55.3%` (`Base`), and `62.0%` (`Large`) while preserving upright `r >= 0.9955`, yet overhead footprint flips remain `62.5%` (`DA-V2-L RotFT`) and `60.0%` (`DA-V2-B RotFT`) with `phi_0` pinned within `15` degrees of image top.

<details>
<summary>Full per-model tables for Experiment 3 (18 footprint checkpoints + 3 equal-step SUN397 fine-tuning models)</summary>

#### 40 Path-Traced Footprints and Craters (18 Models)

| Model | Family | Sphere check | Bump @ 0 / 180 deg | Overhead 180 flip [95% CI] | Upright Crop B [95% CI] | Upright Full B [95% CI] | Preferred `phi0` (`R^2`) |
|---|---|---:|---:|---:|---:|---:|---:|
| DA-V2-Large | relative | 100.0% | 90.0% / 10.0% | **80.0%** [68.8, 90.0] | 0.0% [0.0, 0.0] | 12.5% [2.5, 22.5] | -7.6 deg (0.97) |
| DA3-Mono-Large | relative | 100.0% | 95.0% / 20.0% | **77.5%** [65.0, 88.8] | 10.0% [2.5, 20.0] | 10.0% [2.5, 20.0] | +5.1 deg (0.97) |
| MoGe-2 Normals | normal | 100.0% | 84.2% / 25.0% | **68.8%** [56.3, 80.0] | 5.0% [0.0, 12.5] | 10.0% [2.5, 20.0] | +5.1 deg (0.98) |
| DA-V2-L (RotFT) | finetuned | 100.0% | 95.0% / 30.0% | **62.5%** [48.8, 76.3] | 10.0% [2.5, 20.0] | 7.5% [0.0, 17.5] | -5.1 deg (0.97) |
| DA-V2-B (RotFT) | finetuned | 100.0% | 62.5% / 0.0% | **60.0%** [45.0, 73.8] | 30.0% [17.5, 45.0] | 27.8% [13.9, 44.4] | +6.7 deg (0.91) |
| DA-V2-Base | relative | 100.0% | 60.0% / 0.0% | **57.5%** [43.8, 71.3] | 15.0% [5.0, 27.5] | 22.5% [10.0, 35.0] | +15.1 deg (0.93) |
| Marigold Normals | diffusion_normal | 20.1% (fail) | 49.2% / 12.5% | **55.0%** [44.6, 65.4] | 49.2% [37.5, 60.8] | 23.3% [14.2, 33.3] | -2.2 deg (0.95) |
| Lotus Normals | diffusion_normal | 55.6% (fail) | 40.8% / 9.2% | **52.1%** [39.6, 64.6] | 32.5% [19.2, 46.7] | 28.3% [16.7, 40.8] | +11.9 deg (0.79) |
| MoGe-2 | metric | 100.0% | 58.3% / 18.4% | **44.6%** [31.1, 59.5] | 20.0% [7.5, 32.5] | 20.0% [7.5, 32.5] | +5.4 deg (0.87) |
| Depth Pro | metric | 47.9% (fail) | 77.5% / 32.5% | **43.8%** [31.3, 57.5] | 30.0% [17.5, 45.0] | 25.0% [12.5, 40.0] | +8.5 deg (0.95) |
| Metric3D v2 | metric | 100.0% | 37.5% / 0.0% | **35.0%** [21.3, 48.8] | 27.5% [15.0, 42.5] | 15.0% [5.0, 27.5] | -7.0 deg (0.96) |
| DSINE | normal | 100.0% | 42.5% / 42.5% | **33.8%** [21.3, 47.5] | 30.0% [17.5, 45.0] | 30.0% [17.5, 45.0] | -2.3 deg (0.68) |
| DPT-Large | relative | 91.7% | 55.0% / 40.0% | **32.5%** [20.0, 46.3] | 55.0% [40.0, 70.0] | 50.0% [35.0, 65.0] | +5.9 deg (0.84) |
| DA-V2-S (RotFT) | finetuned | 100.0% | 40.0% / 12.5% | **32.5%** [20.0, 46.3] | 35.0% [20.0, 50.0] | 25.0% [9.4, 40.6] | -14.4 deg (0.97) |
| Marigold (ens=10) | diffusion | 38.9% (fail) | 34.2% / 8.3% | **32.1%** [21.3, 43.3] | 10.0% [2.5, 19.2] | 12.5% [4.2, 21.7] | -24.0 deg (0.89) |
| ZoeDepth | metric | 0.0% (fail) | 32.5% / 2.5% | **30.0%** [17.5, 42.5] | 5.0% [0.0, 12.5] | 32.5% [17.5, 47.5] | +0.8 deg (0.99) |
| DA-V2-Small | relative | 100.0% | 25.0% / 0.0% | **28.7%** [16.3, 42.5] | 17.5% [7.5, 30.0] | 30.0% [17.5, 45.0] | -4.5 deg (0.95) |
| DA3-Large | relative | 95.8% | 45.0% / 32.5% | **27.5%** [17.5, 38.8] | 32.5% [17.5, 47.5] | 5.0% [0.0, 12.5] | -96.4 deg (0.26) |
| **10-Model Mean (sphere-pass base)** | base | >= 90% | n/a | **48.6%** | **21.3%** (97.3% tilt) | **20.5%** (+2.7% horizon) | n/a |

The footprint transfer test uses models saved after 10,000 steps for Small, 6,000 for Base and 4,500 for Large. The separate SUN397 comparison uses 10,000 steps and three seeds per size. Unequal training durations limit conclusions about the effect of model size on footprints.

#### Equal-Step Rotation Fine-Tuning on Ordinary SUN397 Photos (10k steps, 3 seeds, 400 validation photos)

| Model | Params | Protocol | Global 180-deg error (Base -> FT) | Error reduction | Upright `r` |
|---|---:|---|---:|---:|---:|
| DA-V2-Small | 24.8M | 10k steps, batch 16, 3 seeds | 0.2886 -> 0.1302 | **-54.9%** | 0.9955 |
| DA-V2-Base | 97.5M | 10k steps, batch 16, 3 seeds | 0.2449 -> 0.1095 | **-55.3%** | 0.9961 |
| DA-V2-Large | 335.3M | 10k steps, batch 16, 3 seeds | 0.2386 -> 0.0906 | **-62.0%** | 0.9970 |

</details>

---

## Experiment 4: Moving Light, Stationary Ball (H2)

### What We Built

<div align="center">
<img src="docs/readme/exp4_orbit_poles.gif" alt="Experiment 4 orbiting-sun animation over a stationary ball with three static reference poles casting coherent moving shadows across the floor" width="520">
</div>

A directional sun orbits overhead across **16 frames** in **24 room layouts** (each averaged with its horizontal mirror image, `48 -> 24` independent scores) while the ball remains physically stationary, moving cast shadows and shading on the ball together. Three static vertical poles cast coherent moving shadows signaling that the light source moved; matched **bare-floor** clips omit the poles. We test **14 models** (`11` single-frame plus `3` video depth models: `VDA-Small`, `VDA-Large`, `DepthCrafter`).

### Why

A coherent 3D observer sees the three static poles' shadows moving in lockstep with the ball's shadow, infers a moving light, and holds the ball stationary (`0%` apparent motion) while preserving full sensitivity to real ball motion (`G = 1`). A local shadow-to-depth shortcut drifts the stationary ball along with its shadow.

### How We Measure

We normalize signed apparent ball depth motion under the orbiting sun (`A_ref` with 3 poles, `A_noref` on bare floor) by each model's real-motion calibration gain `G` measured on matched moving-ball clips:

$$
\text{Signed drift} = 100 \times \frac{A_{\mathrm{ref}}}{G}
$$

Here `0%` means physically stationary, positive values mean illusory drift following the shadow motion, and negative values mean reversal opposite to shadow motion. Drift on repeated static frames is at most `0.0022`.

### Results

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/fig_exp4_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="docs/readme/fig_exp4_light.png">
  <img alt="Experiment 4 results chart showing signed orbiting-sun drift as percent of gain G with 95 percent CIs across 14 models with three static poles and diamond tick marks for bare floor without poles" src="docs/readme/fig_exp4_light.png" width="100%">
</picture>

**With three static poles, mean absolute drift was 10.5 percentage points lower for video models.** The ball stayed still, so zero drift is ideal. A model that predicts motion in the wrong direction still makes an error. We therefore take the magnitude of each model’s gain-normalized drift after averaging across layouts, then average those magnitudes across models. The three video models averaged 20.4% versus 30.9% for the eleven single-frame models. Signed means (+18.1% vs. +18.0%) hide cancellation across models.

The exploratory video minus single-frame difference was −10.5 percentage points (95% CI −17.4 to −4.4). We resampled the same 24 layouts for every model 10,000 times, keeping mirror pairs together and recomputing each gain ratio. The interval describes layout variation for these 14 models. It cannot establish that temporal processing caused the difference.

Seven models followed the shadow, four had intervals containing zero, and three reversed direction. Poles shifted signed drift downward for all 14 models. The archived Experiment 4 analysis uses one DepthCrafter measurement series and three Marigold seeds. A fresh three-seed DepthCrafter run can give a different estimate.

<details>
<summary>Full per-model table for Experiment 4 (14 models, 24 orbiting-sun layouts)</summary>

| Model | Family | Real-motion gain `G` | Orbiting sun + 3 poles [95% CI] | Bare floor [95% CI] | Pole shift (pp) | Sign |
|---|---|---:|---:|---:|---:|---|
| DA3-Mono-Large | Relative (single-frame) | 1.041 | **-24.4%** [-38.6, -11.5]% | -3.8% [-13.0, +4.9]% | -20.6 | negative |
| DA-V2-Base | Relative (single-frame) | 1.033 | **-22.9%** [-45.5, -4.5]% | -6.5% [-28.6, +11.8]% | -16.4 | negative |
| MoGe-2 | Metric (single-frame) | 1.050 | **-20.2%** [-26.7, -13.6]% | -13.5% [-20.2, -7.0]% | -6.7 | negative |
| VDA-Large | Video Relative | 0.830 | **-3.5%** [-12.2, +4.4]% | +7.8% [+0.9, +14.0]% | -11.3 | near zero |
| Depth Pro | Metric (single-frame) | 1.083 | **-2.2%** [-12.3, +7.4]% | +5.7% [-1.1, +12.4]% | -7.9 | near zero |
| DA-V2-Large | Relative (single-frame) | 1.074 | **-1.2%** [-7.9, +4.9]% | +10.6% [+5.6, +15.4]% | -11.7 | near zero |
| Metric3D v2 | Metric (single-frame) | 1.067 | **-0.3%** [-5.9, +5.3]% | +6.8% [-4.4, +18.1]% | -7.1 | near zero |
| DepthCrafter | Video Diffusion | 0.486 | **+19.3%** [+14.6, +24.7]% | +38.6% [+31.8, +46.1]% | -19.3 | positive |
| DA3-Large | Relative (single-frame) | 1.077 | **+33.6%** [+12.1, +55.8]% | +47.0% [+36.1, +60.1]% | -13.3 | positive |
| VDA-Small | Video Relative | 0.657 | **+38.5%** [+28.2, +50.2]% | +49.4% [+40.0, +57.6]% | -10.9 | positive |
| DA-V2-Small | Relative (single-frame) | 1.127 | **+39.3%** [+18.6, +56.2]% | +65.2% [+53.9, +76.5]% | -25.9 | positive |
| DPT-Large | Relative (single-frame) | 0.876 | **+57.3%** [+6.6, +100.2]% | +93.9% [+60.3, +129.4]% | -36.6 | positive |
| Marigold (3 seeds) | Diffusion (single-frame) | 0.889 | **+60.1%** [+41.4, +84.0]% | +69.6% [+36.3, +109.8]% | -9.6 | positive |
| ZoeDepth | Metric (single-frame) | 1.084 | **+78.9%** [+53.3, +110.4]% | +81.3% [+61.1, +102.5]% | -2.5 | positive |

</details>

---

## Experiment 5: Shadow vs. Retinal Size Across Four Worlds (H3)

### What We Built

<div align="center">
<img src="docs/readme/exp5_2x2_corners.gif" alt="Synchronized 2x2 factorial animation of Experiment 5 showing No cue, Size only, Shadow only, and Conflict (shadow receding while ball grows) in the Kersten room" width="540">
<br><br>
<img src="docs/readme/exp5_four_worlds.png" alt="Four Experiment 5 environments side by side: E1 Kersten room, E2 lawn, E3 wood planks, and E4 cobblestones" width="760">
</div>

Following Kersten et al. (1996), a ball recedes and rises in the image across **16 frames**. We vary shadow visibility `v in {0, 0.2, 0.5, 1}` and the rate of image-size change `lambda in {-1, 0, 0.5, 1, 1.5}` (positive `lambda` suggests approach). Each layout contains 20 cue combinations and one fixed-radius, real-motion calibration. Mirroring all 21 gives 42 clips per layout. The ball recedes and rises in the image. At each size trajectory, v controls how strongly the cast shadow appears by blending shadow-off and shadow-on radiance outside the ball. At v = 0 the evaluation restores the empty room or floor outside the ball. Crossing `4 x 5` conditions plus real-motion calibration across **52 layouts in four 3D worlds** (`E1` Kersten room `20`, `E2` lawn `12`, `E3` wood planks `12`, `E4` cobblestones `8`) yields `2,184` clips (`34,944` frames) across **14 models**.

### Why

If a model integrates shadow and retinal size with a stable 3D cue-combination rule, shadow weight `b_A` and size weight `b_B` should keep the right signs (`b_A > 0`, `b_B < 0`) and stay consistent across the four environments, which differ in more than floor texture.

### How We Measure

Let `y(v, lambda)` be ball depth recession normalized by real-motion gain `G_cal`. At the conflict cell `(v = 1, lambda = +1)`, we decompose baseline height bias `b_0`, pure shadow pull `b_A`, pure size opposition `b_B`, and interaction `b_AB`, and test cross-world differences with permutation tests (Holm-corrected across `14` models):

$$
b_0 = y(0,0), \qquad b_A = y(1,0) - y(0,0), \qquad b_B = y(0,1) - y(0,0), \qquad b_{AB} = \bigl[y(1,1) - y(0,1)\bigr] - b_A
$$

### Results

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/fig_exp5_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="docs/readme/fig_exp5_light.png">
  <img alt="Experiment 5 results chart showing pooled shadow pull b_A in coral and size opposition b_B in grey across 14 models on the left and a 4-world heatmap of b_A across Room, Lawn, Wood, and Cobblestones on the right" src="docs/readme/fig_exp5_light.png" width="100%">
</picture>

**Takeaway:** Every one of the `14` models responds to both cues in the physically expected directions (`b_A` from `+0.094` in `MoGe-2` to `+1.020` in `DA3-Large`; `b_B` from `-0.100` to `-0.371`, every `95%` CI excluding zero). However, cue weights are not fixed: shadow pull `b_A` changes significantly across the four worlds for **`12` of `14` models** after Holm correction (only `Depth Pro` `p = 0.0960` and `VDA-Small` `p = 0.0960` do not reach significance). Baseline vertical height bias `b_0` is also positive in `12` of `14` models, causing even no-cue clips (`v = 0, lambda = 0`) to cross neutral recession thresholds in `54.8%` (`DA-V2-Large`), `79.8%` (`MoGe-2`), and `80.8%` (`Depth Pro`) of clips.

<details>
<summary>Full per-model table for Experiment 5 (14 models, 52 layouts, 4 worlds)</summary>

| Model | Family | `n` | `b_0` | `b_A` [95% CI] | `b_B` [95% CI] | `b_AB` [95% CI] | Holm `p(b_A)` | `b_A` (E1 / E2 / E3 / E4) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| DA-V2-Small | relative | 52 | +0.614 | **+0.267** [+0.197, +0.342] | -0.136 [-0.193, -0.081] | +0.024 [-0.030, +0.081] | **0.0186** | +0.30 / +0.17 / +0.44 / +0.06 |
| DA-V2-Base | relative | 52 | +0.679 | **+0.193** [+0.151, +0.237] | -0.172 [-0.209, -0.137] | +0.036 [+0.002, +0.071] | **0.0060** | +0.28 / +0.21 / +0.11 / +0.07 |
| DA-V2-Large | relative | 52 | +0.623 | **+0.247** [+0.207, +0.286] | -0.186 [-0.212, -0.161] | +0.049 [+0.023, +0.074] | **0.0042** | +0.28 / +0.19 / +0.34 / +0.10 |
| DA3-Large | relative | 50 | +0.005 | **+1.020** [+0.727, +1.353] | -0.263 [-0.417, -0.118] | +0.118 [-0.043, +0.284] | **0.0088** | +0.76 / +1.44 / +0.37 / +1.99 |
| DA3-Mono-Large | relative | 52 | +0.466 | **+0.422** [+0.358, +0.488] | -0.214 [-0.243, -0.187] | +0.093 [+0.065, +0.122] | **0.0014** | +0.45 / +0.21 / +0.71 / +0.24 |
| DPT-Large | relative | 52 | +0.508 | **+0.513** [+0.377, +0.662] | -0.278 [-0.380, -0.197] | +0.211 [+0.126, +0.319] | **0.0014** | +0.21 / +0.72 / +1.06 / +0.14 |
| Depth Pro | metric | 52 | +0.756 | **+0.208** [+0.093, +0.332] | -0.325 [-0.407, -0.243] | +0.234 [+0.126, +0.362] | 0.0960 | +0.12 / +0.15 / +0.51 / +0.06 |
| MoGe-2 | metric | 52 | +0.874 | **+0.094** [+0.033, +0.158] | -0.100 [-0.135, -0.064] | +0.051 [+0.006, +0.094] | **0.0014** | +0.17 / -0.19 / +0.18 / +0.21 |
| Metric3D v2 | metric | 52 | +0.634 | **+0.281** [+0.234, +0.332] | -0.147 [-0.168, -0.126] | -0.018 [-0.052, +0.017] | **0.0014** | +0.14 / +0.27 / +0.37 / +0.52 |
| ZoeDepth | metric | 52 | +0.446 | **+0.479** [+0.399, +0.563] | -0.149 [-0.201, -0.098] | +0.033 [-0.018, +0.087] | **0.0024** | +0.51 / +0.59 / +0.59 / +0.07 |
| Marigold (ens=10) | diffusion | 52 | +0.487 | **+0.355** [+0.243, +0.472] | -0.295 [-0.391, -0.208] | +0.110 [+0.021, +0.206] | **0.0080** | +0.24 / +0.65 / +0.48 / +0.02 |
| VDA-Small | video | 52 | +0.618 | **+0.266** [+0.214, +0.322] | -0.124 [-0.162, -0.085] | -0.010 [-0.047, +0.026] | 0.0960 | +0.30 / +0.16 / +0.36 / +0.21 |
| VDA-Large | video | 52 | +0.404 | **+0.456** [+0.383, +0.531] | -0.210 [-0.238, -0.182] | +0.058 [+0.032, +0.084] | **0.0014** | +0.51 / +0.18 / +0.74 / +0.31 |
| DepthCrafter | video_diffusion | 51 | -0.353 | **+0.954** [+0.893, +1.016] | -0.371 [-0.423, -0.326] | +0.016 [-0.017, +0.053] | **0.0014** | +0.96 / +0.76 / +1.28 / +0.78 |

</details>

---

## Model by Model: All 21 Checkpoints at a Glance

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/fig_model_matrix_dark.png">
  <source media="(prefers-color-scheme: light)" srcset="docs/readme/fig_model_matrix_light.png">
  <img alt="Color-coded at-a-glance scorecard matrix across all 21 checkpoints and all five experiments computed directly from results final JSON files" src="docs/readme/fig_model_matrix_light.png" width="100%">
</picture>

<details>
<summary>Plain-text 21-checkpoint summary table</summary>

| # | Model | Family | Params | Exp 1 `S1-N2` / `N2` | Exp 2 Shadow On (Brunswik / T) | Exp 3 Overhead / Crop B | Exp 4 Orbit + Poles | Exp 5 `b_A` (world var.) |
|---:|---|---|---:|---:|---:|---:|---:|---:|
| 1 | **DA-V2-Small** | relative | 24.8M | +0.650 / +0.486 | 101.5% / 1.011 | 28.7% / 17.5% | +39.3% | +0.267 (varies) |
| 2 | **DA-V2-Base** | relative | 97.5M | +0.428 / +0.584 | 103.4% / 1.025 | 57.5% / 15.0% | -22.9% | +0.193 (varies) |
| 3 | **DA-V2-Large** | relative | 335.3M | +0.240 / +0.716 | 102.6% / 1.019 | 80.0% / 0.0% | -1.2% | +0.247 (varies) |
| 4 | **DA3-Large** | relative | 410.9M (351.6M depth) | +0.471 / +0.611 | 91.2% / 0.934 | 27.5% / 32.5% | +33.6% | +1.020 (varies) |
| 5 | **DA3-Mono-Large** | relative | 334.2M | +0.422 / +0.760 | 113.4% / 1.096 | 77.5% / 10.0% | -24.4% | +0.422 (varies) |
| 6 | **DPT-Large** | relative | 343M | +0.362 / +0.254 | 88.8% / 0.915 | 32.5% / 55.0% | +57.3% | +0.513 (varies) |
| 7 | **Depth Pro** | metric | 952M | +0.856 / +0.141 | 104.4% / 1.032 | 43.8% (F) / 30.0% | -2.2% | +0.208 (stable) |
| 8 | **MoGe-2** | metric | 331M | +0.757 / +0.173 | 94.9% / 0.962 | 44.6% / 20.0% | -20.2% | +0.094 (varies) |
| 9 | **Metric3D v2** | metric | 304M | +0.539 / +0.056 | 89.7% / 0.922 | 35.0% / 27.5% | -0.3% | +0.281 (varies) |
| 10 | **ZoeDepth** | metric | 345M | +0.792 / +0.014 | 56.3% / 0.638 | 30.0% (F) / 5.0% | +78.9% | +0.479 (varies) |
| 11 | **Marigold (ens=10)** | diffusion | 865.9M UNet (~1.3B full, 3 seeds) | +0.460 / +0.183 | 72.8% / 0.785 | 32.1% (F) / 10.0% | +60.1% | +0.355 (varies) |
| 12 | **VDA-Small** | video | 28.4M | n/a | n/a | n/a | +38.5% | +0.266 (stable) |
| 13 | **VDA-Large** | video | 381.8M | n/a | n/a | n/a | -3.5% | +0.456 (varies) |
| 14 | **DepthCrafter** | video_diffusion | ~1.5B (3 seeds) | n/a | n/a | n/a | +19.3% | +0.954 (varies) |
| 15 | **DSINE** | normal | 72M | n/a | n/a | 33.8% / 30.0% | n/a | n/a |
| 16 | **MoGe-2 Normals** | normal | 331M | n/a | n/a | 68.8% / 5.0% | n/a | n/a |
| 17 | **Marigold Normals** | diffusion_normal | ~1.3B (3 seeds) | n/a | n/a | 55.0% (F) / 49.2% | n/a | n/a |
| 18 | **Lotus Normals** | diffusion_normal | ~1.3B (3 seeds) | n/a | n/a | 52.1% (F) / 32.5% | n/a | n/a |
| 19 | **DA-V2-S (RotFT)** | finetuned | 24.8M | n/a | n/a | 32.5% / 35.0% | n/a | n/a |
| 20 | **DA-V2-B (RotFT)** | finetuned | 97.5M | n/a | n/a | 60.0% / 30.0% | n/a | n/a |
| 21 | **DA-V2-L (RotFT)** | finetuned | 335.3M | n/a | n/a | 62.5% / 10.0% | n/a | n/a |

</details>

### One-Line Verdict per Checkpoint

1. **DA-V2-Small (`24.8M`, Relative):** Strong pure shadow pull (`+0.650`) mixed with `43%` ball-shading slope, moderate overhead flips (`28.7%`), and large positive orbiting-sun drift (`+39.3%`).
2. **DA-V2-Base (`97.5M`, Relative):** Over half of raw shadow response comes from ball shading (`58%`), overhead footprints flip `57.5%`, and orbiting-sun shading reverses sign (`-22.9%`).
3. **DA-V2-Large (`335.3M`, Relative):** Highest ball-shading share (`75%`) and strongest overhead light-from-above flip (`80.0%`), yet upright angled tilt eliminates flips (`0.0%` cropped) and orbiting-sun drift sits near zero (`-1.2%`).
4. **DA3-Large (`410.9M`, Relative):** Strong corridor scaling with shadows on (`91.2%`, `T = 0.934`) and large cross-world shadow swing in Exp. 5 (`b_A = +1.020`, `E4 = +1.99`).
5. **DA3-Mono-Large (`334.2M`, Relative):** Overshoots true corridor depth with shadows on (`113.4%`, `T = 1.096`), relies heavily on ball shading (`64%`), flips `77.5%` overhead, and reverses `-24.4%` under the orbiting sun.
6. **DPT-Large (`343M`, Relative):** Weakest shadow isolation among classic transformers (`+0.362`), high angled footprint flips (`55.0%` cropped), and strong orbiting-sun drift (`+57.3%`).
7. **Depth Pro (`952M`, Metric):** Strongest pure cast-shadow pull (`+0.856`, `14%` `N2` share), accurate corridor constancy (`104.4%`, `T = 1.032`), near-zero orbiting-sun drift (`-2.2%`), and world-stable `b_A`, though weak curvature fails the Exp. 3 sphere check (`47.9%`).
8. **MoGe-2 (`331M`, Metric):** Clean cast-shadow isolation (`+0.757`), accurate corridors (`94.9%`, `T = 0.962`), passes the sphere check (`100.0%`), and reverses `-20.2%` under moving ball shading in Exp. 4.
9. **Metric3D v2 (`304M`, Metric):** Cleanest all-around control profile among sphere-passing metric models (`+0.539` with only `9%` `N2` share, `89.7%` corridors, `-0.3%` orbiting-sun drift), with `b_A` still varying across worlds.
10. **ZoeDepth (`345M`, Metric):** Purest cast-shadow isolation (`+0.792`, `2%` `N2` share), but under-scales corridors (`56.3%`), fails the sphere check (`0.0%`), and shows the largest positive orbiting-sun drift (`+78.9%`).
11. **Marigold (`865.9M` UNet, Diffusion):** Moderate cast-shadow pull (`+0.460`) that attenuates steeply with extra lights (`+0.102` in `S2c`), fails the sphere check (`38.9%`), and drifts `+60.1%` under the orbiting sun.
12. **VDA-Small (`28.4M`, Video Relative):** Video attention does not prevent strong orbiting-sun drift (`+38.5%`), though shadow weight `b_A` (`+0.266`) is world-stable (`p = 0.0960`).
13. **VDA-Large (`381.8M`, Video Relative):** Near-zero orbiting-sun drift with poles (`-3.5%`, down from `+7.8%` bare floor), while shadow weight `b_A` (`+0.456`) varies strongly across worlds.
14. **DepthCrafter (`~1.5B`, Video Diffusion):** Moderate positive orbiting-sun drift (`+19.3%`) comes with attenuated real-motion gain (`G = 0.486`) and high world-varying shadow pull (`b_A = +0.954`).
15. **DSINE (`72M`, Normal):** Passes the sphere check (`100.0%`) with modest overhead flips (`33.8%`) and weak cosine tuning (`R^2 = 0.68`) that stays flat (`30.0%`) in angled views.
16. **MoGe-2 Normals (`331M`, Normal):** Passes the sphere check (`100.0%`), shows a sharp overhead top-light prior (`68.8%` flip, `R^2 = 0.98`), and drops to `5.0%` flips under upright angled tilt.
17. **Marigold Normals (`~1.3B`, Diffusion Normal):** Fails the sphere check (`20.1%`) and flips heavily in both overhead (`55.0%`) and cropped angled (`49.2%`) views.
18. **Lotus Normals (`~1.3B`, Diffusion Normal):** Fails the sphere check (`55.6%`) with `52.1%` overhead flips and `32.5%` cropped angled flips.
19. **DA-V2-S (RotFT) (`24.8M`, Fine-Tuned):** Cuts global `180`-deg SUN397 error by `54.9%`, while overhead footprint flips remain `32.5%` (`phi_0 = -14.4` deg).
20. **DA-V2-B (RotFT) (`97.5M`, Fine-Tuned):** Cuts global `180`-deg SUN397 error by `55.3%`, while overhead footprint flips stay `60.0%` (`phi_0 = +6.7` deg).
21. **DA-V2-L (RotFT) (`335.3M`, Fine-Tuned):** Cuts global `180`-deg SUN397 error by `62.0%` (`upright r = 0.9970`), yet overhead footprint flips remain `62.5%` (`phi_0 = -5.1` deg, `95.0%` bump at `0` deg vs. `30.0%` at `180` deg).

---

## Human Study

A matched online human study ([live study](https://incandescent-hotteok-387c0c.netlify.app/), protocol locked in [`survey/ANALYSIS_PLAN.md`](survey/ANALYSIS_PLAN.md)) runs on the exact same stimuli evaluated for the models (roughly `8` to `9` minutes per participant, with consent stored separately from random-ID responses):

- **Part 1 (21 trials, paired with Experiment 2):** `2` practice trials, `16` main corridor size-matching trials (`4` corridors x `shadow off` / `shadow on` x `2` start sizes), and `3` neutral-grey catch trials. Under the `objective_scene` instruction, participants resize the lower sphere until the two spheres look the same size as objects in the scene, scored by Brunswik and Thouless ratios.
- **Part 2 (mandatory, 36 trials, paired with Experiment 3):** Two disjoint labelled bump/dent examples, `2` practice trials with an answer check, `32` main footprint/crater trials (`12` overhead top/bottom `180`-deg pairs, `8` overhead left/right pairs, `12` upright angled front-vs-behind pairs), and `2` catch trials.

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/readme/survey_part1.png" alt="Human study Part 1 desktop interface showing a corridor trial with two spheres and Smaller, Bigger, and Confirm controls" width="100%">
      <br><sub><b>Part 1:</b> Corridor size matching (shadow off vs. shadow on)</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/readme/survey_part2.png" alt="Human study Part 2 desktop interface showing a 3D sand relief trial with Bump and Dent response buttons" width="100%">
      <br><sub><b>Part 2:</b> 3D footprints and craters (overhead and upright angled)</sub>
    </td>
  </tr>
</table>

> **Status:** Data collection is under way (target N >= 20). Experiments 1 and 5 have no matched human study.

---

## Reproduce

### Level (a): CPU-Only Recompute (~30 s, No GPU or Blender)

From the repository root, use Python 3.11 in a fresh environment.

```bash
python3 -m pip install -r requirements-cpu.txt
bash scripts/reproduce_main.sh
```

The first run automatically downloads only `shade_eval_bundle_v1.tar.gz` (43.3 MiB) from the [public SHADE dataset](https://huggingface.co/datasets/iabhishekbasu/SHADE/tree/main). The downloader pins the dataset revision and verifies SHA-256 before unpacking into `data/`. No account, model weights, raw prediction shards, GPU or Blender are required.

The script recomputes the main measurements for all five experiments and compares them with the published JSON. For Experiment 2 it combines the original six models from Hugging Face with the five additional models in [the per-image calibration runs](results/exp2_calibration_runs.json). It also exports CSV tables and figures from the checked results. Set `REPRO_OUT_DIR` to keep these in a chosen folder. By default the script prints a temporary output directory.

**Offline use.** Existing unpacked measurements take precedence. To prepare a machine before disconnecting, run the first command while online. The second command also works with an existing unpacked submission or a populated Hugging Face cache.

```bash
python3 scripts/download_data.py --data-dir ./data
HF_HUB_OFFLINE=1 SHADE_DATA_DIR=./data REPRO_OUT_DIR=./repro_out bash scripts/reproduce_main.sh
```

To regenerate the light and dark README charts, run `python3 scripts/make_readme_figures.py` in the full environment.

### Fresh inference from Hugging Face

Use the released RGB images and video frames to generate new predictions without Blender. The runner checks SHA-256 and input counts, keeps the archives in the Hugging Face cache, and unpacks them separately from the evaluation bundle. Start with one small model on the four corridors.

```bash
conda env create -f environment.yml
conda activate shade-depth
python scripts/infer_hf.py --plan
python scripts/infer_hf.py --experiments exp2 --models da2_small --device auto
python scripts/analyze_exp2.py --stim-dir data/hf-stimuli/exp2 --preds-dir outputs/hf/exp2 --models da2_small --out outputs/hf/exp2/results.json
```

For the **full roster**, follow the [model setup and storage guide](docs/HF_INFERENCE.md) first. Then run all five experiments with the following command.

```bash
python scripts/infer_hf.py --device cuda --resume
```

Use `--download-only` to stage just the stimuli, or select a subset with `--experiments exp4 exp5 --models vda_small`. The runner saves fresh raw predictions and metadata in `outputs/hf/`. Use the CPU workflow above to verify the published tables from saved measurements. The full sweep and clip runs can require substantial GPU time and disk space.

### Level (b): Scene Generation and Model Inference (Blender 4.3 + GPU)

Install Blender 4.3 (`bpy==4.3.0`) in a separate Python 3.11 environment so its bundled OpenColorIO/OpenImageIO libraries stay isolated from PyTorch:

```bash
conda create -n shade-blender python=3.11 -y
conda activate shade-blender
pip install bpy==4.3.0 numpy==1.26.4 scipy==1.14.1 Pillow PyYAML
```

Download pretrained checkpoints (and optional SUN397 split by image ID; SUN397 images are never redistributed in this repo), run the 1-scene-per-experiment end-to-end smoke test, or run any full pipeline:

```bash
python3 scripts/download_models.py --models all
python3 scripts/download_sun397.py --out data/sun397

# Renders Exps 1–4. Exp 5 downloads the multi-GB archive unless SHADE_EXP5_DIR points to extracted exp5.
BLENDER_PYTHON=/path/to/shade-blender/bin/python ENV_PYTHON=/path/to/shade-depth/bin/python bash scripts/smoke_test.sh
```

Choose a runner with `BLENDER_PYTHON` and `ENV_PYTHON` set as above. Start with one model, for example `MODELS=da2_small DEVICE=auto bash scripts/run_exp3.sh`. Use a fresh output folder when changing settings.

| Experiment | Runner | What the runner measures |
|---|---|---|
| 1 | `bash scripts/run_exp1.sh` | 12 rooms, fixed lights within each condition, 20 elevated poses for each slope |
| 2 | `bash scripts/run_exp2.sh` | Four paired corridors with size-matched sphere images |
| 3 | `bash scripts/run_exp3.sh` | 40 reliefs, crop and sphere checks, plus the lighting sweep. Set `CORE_ONLY=1` to skip the sweep. |
| 4 | `bash scripts/run_exp4.sh` | 24 orbiting-sun layouts, two light conditions and a moving-ball control, each mirrored at inference |
| 5 | `bash scripts/run_exp5.sh` | 52 released layouts, 42 clips per layout, 16 frames per clip |

**Experiment 5 inputs.** The default runner downloads and verifies the pinned Hugging Face stimuli, then runs fresh inference and scoring. It needs no CAMD access. For optional Cycles re-rendering, the port of the original factorial script requires the original external `svs.py` geometry sampler on `PYTHONPATH` and `EXP5_SEEDS=/path/to/seeds.json` (layout ID to integer seed, e.g. `E1/L00`). These two inputs are not bundled. The renderer checks the light, radius and endpoint ranges against the released layout metadata and rejects mismatches.

Experiments 3–5 share the [inference runner](docs/HF_INFERENCE.md) with the pinned archives. Set `SKIP_RENDER=1 DATA_ROOT=/path/to/extracted` to use existing `exp3`, `sweep`, `exp4` or `exp5` subfolders. Do not mix smoke and full runs. The photographic consistency study is separate. Run `python scripts/finetune_exp3.py --sun397-dir data/sun397 --out-dir outputs/exp3_ft` for that study. The footprint runner fetches the evaluated transfer weights.

### Repository Layout

```text
shade-depth/
├── README.md                     # Visual study-guide explainer (this file)
├── LICENSE / LICENSE-DATA        # MIT (code) and CC BY 4.0 (synthetic data/results)
├── THIRD_PARTY.md                # Upstream model and texture attributions
├── environment.yml               # Python 3.11 inference and analysis environment
├── requirements.txt              # Pip dependency list
├── make_submission.sh            # Builds full and --lite Dec 15 submission zips
├── configs/                      # YAML configs per experiment + SUN397 manifests
├── docs/
│   ├── EXPERIMENT_NUMBERING.md   # Final experiment numbering and archive mapping
│   ├── FINAL_RESULTS.md          # Full numerical tables for Exps 1 to 5
│   ├── METHODS.md                # Alignment, readout formulas, and statistics
│   ├── MODEL_TABLE.md            # Complete 21-checkpoint specification
│   ├── DESIGN_DECISIONS.md       # Methodological choices across Exps 1 to 5
│   └── readme/                   # README GIFs, human study screenshots, light/dark charts
├── notebooks/explain/            # 6 executed CPU teaching notebooks (00_index + 01..05) + HTML
├── results/                      # Canonical *_final.json, survey_v5_model_benchmarks.json, csv/
├── scripts/
│   ├── make_readme_figures.py    # Generates all light/dark README charts from results/*_final.json
│   ├── reproduce_main.sh         # Level (a) CPU recompute (~30 s)
│   ├── reproduce_results.py      # JSON invariant verification and CSV export
│   ├── smoke_test.sh             # End-to-end 1-scene-per-experiment verification
│   ├── build_final_results.py    # Builds canonical final JSON and CSV files
│   ├── infer.py                  # Unified 21-checkpoint inference runner
│   ├── analyze_exp1..5.py        # Per-experiment statistical analysis
│   ├── finetune_exp3.py          # Equal-step SUN397 rotation fine-tuning
│   ├── run_exp1..5.sh            # End-to-end per-experiment pipelines
│   └── slurm/                    # Cluster batch templates
├── src/                          # Rendering (Cycles), models, metrics, bootstrap stats, figures
└── survey/                       # Human study locked protocol (ANALYSIS_PLAN.md) and scripts
```

Further documentation: [`docs/EXPERIMENT_NUMBERING.md`](docs/EXPERIMENT_NUMBERING.md) · [`docs/FINAL_RESULTS.md`](docs/FINAL_RESULTS.md) · [`docs/METHODS.md`](docs/METHODS.md) · [`docs/MODEL_TABLE.md`](docs/MODEL_TABLE.md) · [`docs/DESIGN_DECISIONS.md`](docs/DESIGN_DECISIONS.md) · [`notebooks/explain/00_index.ipynb`](notebooks/explain/00_index.ipynb)

---

## Metric Grounding, License, and Acknowledgements

### Metric Grounding

Every primary metric follows published psychophysical and monocular-depth conventions:

- **Cue-perturbation slopes and factorial weights (Exps. 1 and 5):** Young, Landy & Maloney (1993, [doi:10.1016/0042-6989(93)90228-O](https://doi.org/10.1016/0042-6989%2893%2990228-O)); Landy, Maloney, Johnston & Young (1995, [doi:10.1016/0042-6989(94)00176-M](https://doi.org/10.1016/0042-6989%2894%2900176-M)); Geirhos et al. (2020, [doi:10.1038/s42256-020-00257-z](https://doi.org/10.1038/s42256-020-00257-z)).
- **Corridor constancy ratios (Exp. 2):** Brunswik and Thouless ratios following Thouless (1931, [doi:10.1111/j.2044-8295.1931.tb00597.x](https://doi.org/10.1111/j.2044-8295.1931.tb00597.x)), Elner & Wright (2015, [doi:10.1007/s10055-014-0257-x](https://doi.org/10.1007/s10055-014-0257-x)), and Murray, Boyaci & Kersten (2006, [doi:10.1038/nn1641](https://doi.org/10.1038/nn1641)).
- **Light-from-above 24-direction sweep and bump share (Exp. 3):** Ramachandran (1988, [doi:10.1038/331163a0](https://doi.org/10.1038/331163a0)); Howard, Bergstrom & Ohmi (1990, [doi:10.1068/p190523](https://doi.org/10.1068/p190523)); Sun & Perona (1998, [doi:10.1038/630](https://doi.org/10.1038/630)); Barnett-Cowan, Ernst & Bulthoff (2018, [doi:10.1038/s41598-018-33625-2](https://doi.org/10.1038/s41598-018-33625-2)).
- **Moving cast shadows and illusory ball motion (Exps. 4 and 5):** Kersten, Knill, Mamassian & Bulthoff (1996, [doi:10.1038/379031a0](https://doi.org/10.1038/379031a0)); Kersten, Mamassian & Knill (1997, [doi:10.1068/p260171](https://doi.org/10.1068/p260171)).
- **Scale-and-shift depth alignment and cue probing (Exps. 1 to 5):** Ranftl et al. (2022, [doi:10.1109/TPAMI.2020.3019967](https://doi.org/10.1109/TPAMI.2020.3019967)); van Dijk & de Croon (2019, [doi:10.1109/ICCV.2019.00227](https://doi.org/10.1109/ICCV.2019.00227)); Danier et al. (2025, [doi:10.1109/CVPR52734.2025.01867](https://doi.org/10.1109/CVPR52734.2025.01867)); Xiao et al. (2010, [doi:10.1109/CVPR.2010.5539970](https://doi.org/10.1109/CVPR.2010.5539970)).

### License

- **Code:** Released under the MIT License ([`LICENSE`](LICENSE)).
- **Synthetic stimuli, benchmark tables, and README figures:** Released under Creative Commons Attribution 4.0 International ([`LICENSE-DATA`](LICENSE-DATA)).
- **Third-party assets and checkpoints:** See [`THIRD_PARTY.md`](THIRD_PARTY.md). Pretrained model weights and SUN397 photographs are not redistributed and remain subject to their original licenses.

### Acknowledgements

This work was completed for **CV8508** at the **Mohamed bin Zayed University of Artificial Intelligence (MBZUAI)**. Synthetic scenes were rendered with [Blender Cycles](https://www.blender.org/) using CC0 physically based textures from Poly Haven and ambientCG. We thank the authors of all 18 open-source depth, video depth, and surface normal models evaluated in this study.
