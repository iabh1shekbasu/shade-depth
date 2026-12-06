# SHADE Final Results (Single Source of Truth)

All numbers in this document are generated directly from `results/*_final.json`.

## Hypotheses

- **H1 (Experiments 1 and 2):** Models use cast shadows like people, but some get the effect from shading on the object instead. Evidence: the shadow-off control (`N2`, where Depth Anything models retain 43 to 75% of the response, potentially through shading or other cues), confirmed by the fully lit room (`N1`).
- **H2 (Experiments 3 and 4):** Models rely on 2D light-from-above and stationary-light assumptions rather than recovering global scene lighting or separating light motion from object motion.
- **H3 (Experiment 5):** Models combine cast-shadow and retinal-size cues in the expected directions, with shadow weight depending on the 3D environment.

---

## Experiment 1 (H1): Cast Shadows (12 Rooms, 9 Natural Conditions, 11 Models)

Counts: 12 rooms x 9 natural lighting conditions x 5 viewing rays x 5 poses on each ray = 2,700 posed PNGs plus 60 empty room backgrounds (512x512, 64 samples). No matched human study.

| Model | Family | `S1 - N2` [95% CI] | `S1 - N1` | `N2` 1D Slope | `N2` 2P Slope | `S2a` (2 lights) | `S2b` (3 lights) | `S2c` (4 lights) | `S3_hard` | `S3_med` | `S3_soft` |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Depth Pro | metric | +0.8556 [+0.771, +0.941] | +0.8602 | +0.1409 | +0.0965 | +0.738 | +0.744 | +0.656 | +0.850 | +0.819 | +0.853 |
| ZoeDepth | metric | +0.7922 [+0.631, +0.958] | +0.7088 | +0.0135 | +0.0413 | +0.689 | +0.674 | +0.472 | +0.662 | +0.760 | +0.885 |
| MoGe-2 | metric | +0.7572 [+0.719, +0.794] | +0.7986 | +0.1725 | +0.1653 | +0.657 | +0.613 | +0.500 | +0.756 | +0.763 | +0.780 |
| DA-V2-Small | relative | +0.6496 [+0.504, +0.773] | +0.7579 | +0.4856 | +0.3390 | +0.576 | +0.599 | +0.503 | +0.548 | +0.593 | +0.521 |
| Metric3D v2 | metric | +0.5387 [+0.446, +0.632] | +0.5191 | +0.0562 | +0.0190 | +0.466 | +0.477 | +0.347 | +0.247 | +0.598 | +0.551 |
| DA3-Large | relative | +0.4709 [+0.176, +0.793] | +0.8157 | +0.6110 | +0.6004 | +0.232 | +0.331 | +0.193 | +0.425 | +0.356 | +0.355 |
| Marigold (ens=10) | diffusion | +0.4595 [+0.274, +0.627] | +0.5286 | +0.1828 | +0.0624 | +0.286 | +0.336 | +0.102 | +0.540 | +0.522 | +0.440 |
| DA-V2-Base | relative | +0.4284 [+0.319, +0.525] | +0.4139 | +0.5840 | +0.4560 | +0.408 | +0.409 | +0.372 | +0.347 | +0.399 | +0.403 |
| DA3-Mono-Large | relative | +0.4216 [+0.285, +0.553] | +0.1468 | +0.7603 | +0.6767 | +0.484 | +0.491 | +0.451 | +0.337 | +0.393 | +0.427 |
| DPT-Large | relative | +0.3622 [+0.219, +0.491] | +0.4351 | +0.2539 | +0.0842 | +0.360 | +0.388 | +0.335 | +0.339 | +0.480 | +0.485 |
| DA-V2-Large | relative | +0.2395 [+0.166, +0.311] | +0.4754 | +0.7155 | +0.6633 | +0.300 | +0.324 | +0.323 | +0.217 | +0.261 | +0.324 |

---

## Experiment 2 (H1): Corridors (4 Rendered Corridors, Shadow Off vs Shadow On, 11 Models)

Contact shadows reduced mean absolute depth-ratio error for all 11 models. The predicted ratio moved closer to the true value in 40 of 44 model–corridor pairs.

Counts: 4 rendered PBR corridors at 768x768 (64 samples), ground-truth depth ratio `R_GT = 1.901`. `shadow off` uses the same control as Experiment 1 `N2`: identical scene and light, only the balls' shadows switched off. Paired with the human study Part 1 (`survey/ANALYSIS_PLAN.md`).

| Model | Mode | Shadow Off `R` | Shadow Off Brunswik (% of Truth) | Shadow Off Thouless | Shadow On `R` | Shadow On Brunswik (% of Truth) | Shadow On Thouless |
|---|---|---:|---:|---:|---:|---:|---:|
| Depth Pro | raw_metric | 1.5044 | 56.0% | 0.636 | 1.9409 | 104.4% | 1.032 |
| MoGe-2 | raw_metric | 1.2981 | 33.1% | 0.406 | 1.8549 | 94.9% | 0.962 |
| DA3-Large | bg_aligned_relative | 1.2847 | 31.6% | 0.390 | 1.8216 | 91.2% | 0.934 |
| Metric3D v2 | raw_metric_exact_fx | 1.5131 | 57.0% | 0.645 | 1.8084 | 89.7% | 0.922 |
| DA3-Mono-Large | bg_aligned_relative | 1.2484 | 27.6% | 0.345 | 2.0215 | 113.4% | 1.096 |
| ZoeDepth | raw_metric | 1.1286 | 14.3% | 0.188 | 1.5069 | 56.3% | 0.638 |
| DA-V2-Small | bg_aligned_relative | 1.5523 | 61.3% | 0.685 | 1.9144 | 101.5% | 1.011 |
| DA-V2-Base | bg_aligned_relative | 1.4663 | 51.8% | 0.596 | 1.9315 | 103.4% | 1.025 |
| DA-V2-Large | bg_aligned_relative | 1.3526 | 39.1% | 0.470 | 1.9241 | 102.6% | 1.019 |
| DPT-Large | bg_aligned_relative | 1.4462 | 49.5% | 0.574 | 1.8003 | 88.8% | 0.915 |
| Marigold | bg_aligned_relative | 1.1555 | 17.3% | 0.225 | 1.6562 | 72.8% | 0.785 |

---

## Experiment 3 (H2): Light From Above (40 Footprints/Craters + Ordinary SUN397 Rotation Fine-Tuning)

Counts: 40 rendered footprints and craters (512x512, 40 samples), 24-direction overhead sweeps (`Cam A`), upright angled views (`Cam B` full 512x512 and upright horizon-free crop 256x256, lit from front `az=0` vs behind `az=180`). Paired with the human study Part 2.

Across the 10 sphere-passing baseline models, mean polarity flip drops from **48.58%** (overhead `Cam A` 180-deg turn; 47.36% upright `az=0` vs `180`) to **21.25%** (upright cropped `Cam B`, no horizon) and **20.50%** (upright full `Cam B`, with horizon): **97.3%** of the rescue comes from local oblique surface tilt and **2.7%** from the horizon.

Each material has left and right footprints plus small, medium and large craters. Rendering every variant as a bump and a dent gives 4 × 5 × 2 = 40 scenes. The footprint transfer test uses models saved after 10,000 steps for Small, 6,000 for Base and 4,500 for Large. The separate SUN397 comparison uses 10,000 steps and three seeds per size. Unequal training durations limit conclusions about the effect of model size on footprints.

### Footprint and Crater Metrics (18 Checkpoints)

| Model | Family | Sphere Check | `phi0` (deg) | `R^2` | `Shift180` (deg) | Bump Share @ 0 deg | Bump Share @ 180 deg | Overhead `Cam A` Flip180 [95% CI] | Cropped `Cam B` Upright Front/Back Flip [95% CI] | Full `Cam B` Upright Front/Back Flip [95% CI] |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| DA-V2-Large | relative | 100.0% (pass) | -7.6 | 0.969 | +4.5 | 90.0% | 10.0% | 80.0% [68.8, 90.0] | 0.0% [0.0, 0.0] | 12.5% [2.5, 22.5] |
| DA3-Mono-Large | relative | 100.0% (pass) | +5.1 | 0.966 | -5.7 | 95.0% | 20.0% | 77.5% [65.0, 88.8] | 10.0% [2.5, 20.0] | 10.0% [2.5, 20.0] |
| MoGe-2 Normals | normal | 100.0% (pass) | +5.1 | 0.983 | -4.0 | 84.2% | 25.0% | 68.8% [56.2, 80.0] | 5.0% [0.0, 12.5] | 10.0% [2.5, 20.0] |
| DA-V2-L (RotFT) | finetuned | 100.0% (pass) | -5.1 | 0.968 | +2.9 | 95.0% | 30.0% | 62.5% [48.8, 76.2] | 10.0% [2.5, 20.0] | 7.5% [0.0, 17.5] |
| DA-V2-B (RotFT) | finetuned | 100.0% (pass) | +6.7 | 0.908 | +2.0 | 62.5% | 0.0% | 60.0% [45.0, 73.8] | 30.0% [17.5, 45.0] | 27.8% [13.9, 44.4] |
| DA-V2-Base | relative | 100.0% (pass) | +15.1 | 0.932 | -5.1 | 60.0% | 0.0% | 57.5% [43.8, 71.2] | 15.0% [5.0, 27.5] | 22.5% [10.0, 35.0] |
| Marigold Normals | diffusion_normal | 20.1% (fail) | -2.2 | 0.955 | -7.0 | 49.2% | 12.5% | 55.0% [44.6, 65.4] | 49.2% [37.5, 60.8] | 23.3% [14.2, 33.3] |
| Lotus Normals | diffusion_normal | 55.6% (fail) | +11.9 | 0.791 | -2.5 | 40.8% | 9.2% | 52.1% [39.6, 64.6] | 32.5% [19.2, 46.7] | 28.3% [16.7, 40.8] |
| MoGe-2 | metric | 100.0% (pass) | +5.4 | 0.867 | -7.0 | 58.3% | 18.4% | 44.6% [31.1, 59.5] | 20.0% [7.5, 32.5] | 20.0% [7.5, 32.5] |
| Depth Pro | metric | 47.9% (fail) | +8.5 | 0.953 | +5.9 | 77.5% | 32.5% | 43.8% [31.2, 57.5] | 30.0% [17.5, 45.0] | 25.0% [12.5, 40.0] |
| Metric3D v2 | metric | 100.0% (pass) | -7.0 | 0.955 | +2.6 | 37.5% | 0.0% | 35.0% [21.2, 48.8] | 27.5% [15.0, 42.5] | 15.0% [5.0, 27.5] |
| DSINE | normal | 100.0% (pass) | -2.3 | 0.677 | n/a | 42.5% | 42.5% | 33.8% [21.2, 47.5] | 30.0% [17.5, 45.0] | 30.0% [17.5, 45.0] |
| DPT-Large | relative | 91.7% (pass) | +5.9 | 0.839 | +11.2 | 55.0% | 40.0% | 32.5% [20.0, 46.2] | 55.0% [40.0, 70.0] | 50.0% [35.0, 65.0] |
| DA-V2-S (RotFT) | finetuned | 100.0% (pass) | -14.4 | 0.971 | +5.5 | 40.0% | 12.5% | 32.5% [20.0, 46.2] | 35.0% [20.0, 50.0] | 25.0% [9.4, 40.6] |
| Marigold (ens=10) | diffusion | 38.9% (fail) | -24.0 | 0.886 | -0.6 | 34.2% | 8.3% | 32.1% [21.2, 43.3] | 10.0% [2.5, 19.2] | 12.5% [4.2, 21.7] |
| ZoeDepth | metric | 0.0% (fail) | +0.8 | 0.990 | -4.6 | 32.5% | 2.5% | 30.0% [17.5, 42.5] | 5.0% [0.0, 12.5] | 32.5% [17.5, 47.5] |
| DA-V2-Small | relative | 100.0% (pass) | -4.5 | 0.954 | +4.3 | 25.0% | 0.0% | 28.7% [16.2, 42.5] | 17.5% [7.5, 30.0] | 30.0% [17.5, 45.0] |
| DA3-Large | relative | 95.8% (pass) | -96.4 | 0.264 | n/a | 45.0% | 32.5% | 27.5% [17.5, 38.8] | 32.5% [17.5, 47.5] | 5.0% [0.0, 12.5] |

### Ordinary SUN397 Rotation Fine-Tuning (Global Upside-Down Error, 400 Held-Out Ordinary Photos)

| Model | Protocol | Base `err180` | Fine-Tuned `err180` | Error Reduction | Upright `r` |
|---|---|---:|---:|---:|---:|
| DA-V2-Small | 10k steps, batch 16, 3 seeds | 0.2886 | 0.1302 | -54.9% | 0.9955 |
| DA-V2-Base | 10k steps, batch 16, 3 seeds | 0.2449 | 0.1095 | -55.3% | 0.9961 |
| DA-V2-Large | 10k steps, batch 16, 3 seeds | 0.2386 | 0.0906 | -62.0% | 0.9970 |

---

## Experiment 4 (H2): Moving Light, Still Ball (24 Layouts, Orbiting Sun With 3 Reference Poles, 14 Models)

Counts: 24 layouts x 16 frames (512x384, 48 samples), evaluated unmirrored and horizontally mirrored. Signed drift normalized by each model's own real-motion gain `G` (negative = model moves ball opposite to shadow motion). Sign breakdown (95% CI): 7 positive, 4 near zero, 3 negative. Static control drift <= 0.22%. Reference poles lower positive drift in 14/14 models.

**Video models showed lower mean absolute drift with poles.** The exploratory video minus single-frame difference was −10.5 percentage points (95% CI −17.4 to −4.4). We resampled the same 24 layouts for every model 10,000 times, keeping mirror pairs together and recomputing each gain ratio. The interval describes layout variation for these 14 models. It cannot establish that temporal processing caused the difference.

Video vs single-frame comparison: Video models (`n=3`) average **+18.09%** signed (median `+19.27%`, mean abs `20.43%`, range `-3.51%` to `+38.51%`), compared with single-frame models (`n=11`) at **+18.00%** signed (median `-0.34%`, mean abs `30.93%`, range `-24.38%` to `+78.87%`).

The archived Experiment 4 analysis uses one DepthCrafter measurement series and three Marigold seeds. A fresh three-seed DepthCrafter run can give a different estimate.

| Model | Family | Real-Motion Gain `G` | Orbiting Sun + 3 Poles (%) [95% CI] | Bare Floor Orbiting Sun (%) [95% CI] | Sign |
|---|---|---:|---:|---:|---|
| DA3-Mono-Large | Relative (single-frame) | 1.0408 | -24.38% [-38.56, -11.46] | -3.81% [-12.98, +4.92] | negative |
| DA-V2-Base | Relative (single-frame) | 1.0329 | -22.87% [-45.48, -4.53] | -6.45% [-28.56, +11.77] | negative |
| MoGe-2 | Metric (single-frame) | 1.0501 | -20.18% [-26.68, -13.61] | -13.51% [-20.15, -7.01] | negative |
| VDA-Large | Video Relative | 0.8298 | -3.51% [-12.20, +4.39] | +7.83% [+0.90, +14.03] | near_zero |
| Depth Pro | Metric (single-frame) | 1.0825 | -2.16% [-12.30, +7.42] | +5.71% [-1.07, +12.39] | near_zero |
| DA-V2-Large | Relative (single-frame) | 1.0739 | -1.15% [-7.90, +4.87] | +10.56% [+5.55, +15.35] | near_zero |
| Metric3D v2 | Metric (single-frame) | 1.0668 | -0.34% [-5.87, +5.30] | +6.77% [-4.42, +18.13] | near_zero |
| DepthCrafter | Video Diffusion | 0.4864 | +19.27% [+14.60, +24.66] | +38.56% [+31.84, +46.10] | positive |
| DA3-Large | Relative (single-frame) | 1.0767 | +33.63% [+12.12, +55.82] | +46.97% [+36.10, +60.11] | positive |
| VDA-Small | Video Relative | 0.6570 | +38.51% [+28.16, +50.18] | +49.40% [+40.04, +57.60] | positive |
| DA-V2-Small | Relative (single-frame) | 1.1267 | +39.30% [+18.64, +56.24] | +65.21% [+53.92, +76.51] | positive |
| DPT-Large | Relative (single-frame) | 0.8756 | +57.27% [+6.64, +100.18] | +93.88% [+60.34, +129.39] | positive |
| Marigold (3 seeds) | Diffusion (single-frame) | 0.8888 | +60.05% [+41.41, +83.98] | +69.62% [+36.28, +109.83] | positive |
| ZoeDepth | Metric (single-frame) | 1.0837 | +78.87% [+53.32, +110.41] | +81.34% [+61.06, +102.51] | positive |

---

## Experiment 5 (H3): Shadow vs Size Factorial (4 Worlds, 52 Layouts, 2,184 Clips, 14 Models)

Each layout contains 20 cue combinations and one fixed-radius, real-motion calibration. Mirroring all 21 gives 42 clips per layout. The ball recedes and rises in the image. At each size trajectory, v controls how strongly the cast shadow appears by blending shadow-off and shadow-on radiance outside the ball. At v = 0 the evaluation restores the empty room or floor outside the ball.

Counts: 52 layouts (`E1` Room: 20, `E2` Lawn: 12, `E3` Wood: 12, `E4` Granite: 8), 42 clips per layout, 16 frames per clip (512x384, 28 samples). All 14 models show `bA > 0` and `bB < 0`; 12 of 14 show significant across-world heterogeneity in `bA` after Holm-Bonferroni correction. No matched human study.

| Model | Family | `bA` Shadow [95% CI] | `bB` Size [95% CI] | `bAB` | Holm `p` (`bA`) | `E1` | `E2` | `E3` | `E4` |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| DA-V2-Small | relative | +0.2668 [+0.197, +0.342] | -0.1356 [-0.193, -0.081] | +0.0236 | 0.0186* | +0.301 | +0.169 | +0.444 | +0.064 |
| DA-V2-Base | relative | +0.1928 [+0.151, +0.237] | -0.1718 [-0.209, -0.137] | +0.0363 | 0.0060* | +0.282 | +0.214 | +0.106 | +0.069 |
| DA-V2-Large | relative | +0.2469 [+0.207, +0.286] | -0.1860 [-0.212, -0.161] | +0.0486 | 0.0042* | +0.282 | +0.192 | +0.342 | +0.099 |
| DA3-Large | relative | +1.0195 [+0.727, +1.353] | -0.2626 [-0.417, -0.118] | +0.1176 | 0.0088* | +0.758 | +1.437 | +0.372 | +1.989 |
| DA3-Mono-Large | relative | +0.4221 [+0.358, +0.488] | -0.2141 [-0.243, -0.186] | +0.0929 | 0.0014* | +0.450 | +0.211 | +0.709 | +0.238 |
| DPT-Large | relative | +0.5129 [+0.377, +0.662] | -0.2780 [-0.380, -0.197] | +0.2109 | 0.0014* | +0.205 | +0.723 | +1.064 | +0.140 |
| Depth Pro | metric | +0.2080 [+0.093, +0.332] | -0.3248 [-0.407, -0.243] | +0.2342 | 0.0960 | +0.118 | +0.149 | +0.513 | +0.063 |
| MoGe-2 | metric | +0.0938 [+0.033, +0.158] | -0.0997 [-0.135, -0.064] | +0.0511 | 0.0014* | +0.168 | -0.190 | +0.177 | +0.208 |
| Metric3D v2 | metric | +0.2814 [+0.234, +0.332] | -0.1466 [-0.168, -0.126] | -0.0178 | 0.0014* | +0.141 | +0.269 | +0.368 | +0.521 |
| ZoeDepth | metric | +0.4786 [+0.399, +0.563] | -0.1487 [-0.201, -0.098] | +0.0330 | 0.0024* | +0.510 | +0.587 | +0.589 | +0.070 |
| Marigold (ens=10) | diffusion | +0.3550 [+0.243, +0.472] | -0.2946 [-0.391, -0.208] | +0.1096 | 0.0080* | +0.236 | +0.651 | +0.477 | +0.025 |
| VDA-Small | video | +0.2658 [+0.213, +0.322] | -0.1236 [-0.162, -0.085] | -0.0099 | 0.0960 | +0.297 | +0.155 | +0.360 | +0.211 |
| VDA-Large | video | +0.4564 [+0.383, +0.531] | -0.2098 [-0.238, -0.182] | +0.0583 | 0.0014* | +0.514 | +0.178 | +0.735 | +0.311 |
| DepthCrafter | video_diffusion | +0.9537 [+0.893, +1.016] | -0.3711 [-0.423, -0.326] | +0.0164 | 0.0014* | +0.960 | +0.763 | +1.275 | +0.783 |
