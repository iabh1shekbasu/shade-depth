# Methods, Metrics, and Statistical Notes

This document summarizes the shared rendering conventions, depth alignment rules, readout definitions, and statistical inference procedures used across Experiments 1 to 5 in CV8508 (`src/measure/` and `src/stats/`). All definitions match `docs/FINAL_RESULTS.md` and `docs/DESIGN_DECISIONS.md`.

---

## 1. Procedural Cycles Rendering (`src/rendering/pbr_library.py`)
- All synthetic 3D stimuli are path-traced in **Blender 4.3.0 Cycles** with `AgX` color management (`AgX - Base Contrast`, falling back to `Filmic` if unavailable; linear RGB to sRGB PNG output).
- Every surface shader (oak planks, travertine, slate, limestone, brick, terracotta, sand, snow, mud, painted plaster, brushed metal, procedural grass) is 100% node-based procedural PBR inside `src/rendering/pbr_library.py` with zero external texture bitmaps or HDRIs.
- Ground-truth pinhole camera depth `Z` (metres along the camera optical axis) and exact binary masks (ball, floor, shadow, relief footprint/crater interior, neutral reference ring) are exported from Blender's render passes and camera projection matrix alongside each render.

---

## 2. Raw Output Handling & Alignment (`src/measure/alignment.py`)
Each model wrapper in `src/models/` returns native float32 predictions with explicit `raw_output_type`:
- **`metric_depth`** (`Depth Pro`, `MoGe-2`, `Metric3D v2`, `ZoeDepth`): evaluated directly in metres without GT scale/shift fitting for primary metrics. For `Metric3D v2`, raw canonical-camera depth is rescaled by `fx_px / canonical_focal` using the exact Blender focal length `fx_px`.
- **`disparity`** (`DA-V2-S/B/L`, `DPT-Large`, `VDA-Small`, `VDA-Large`, `DepthCrafter`, `DA-V2 RotFT`): aligned in native disparity space via a 2-pass 5%-trimmed affine fit (`raw = a * (1 / gt_z) + b`) strictly over **non-target background pixels** (excluding the ball and cast shadow), then inverted to metres (`Z = 1 / ((raw - b) / a)` with positive-depth pole guard).
- **`depth` / `affine_depth`** (`DA3-Large`, `DA3-Mono-Large`, `Marigold`): affine-aligned (`a * z + b`) onto ground-truth `Z` over non-target background pixels. In Experiment 2 corridors, `DA3-Large` and `DA3-Mono-Large` are evaluated via background affine alignment to GT corridor depth (`bg_aligned_relative`) before computing `Z_far / Z_near`.
- **`normal`** (`DSINE`, `MoGe-2 Normals`, `Marigold Normals`, `Lotus Normals`): unit 3-vectors `(n_x, n_y, n_z)` in camera coordinates.

---

## 3. Experiment-Specific Readouts (`src/measure/`)
- **Experiment 1 (`exp1_metrics.py`):**
  - Ball depth `Z_ball` is the median aligned (or metric) depth inside the eroded ball mask (excluding boundary bleed).
  - **Pure cast-shadow pull weight `w_s(S1 - N2)`:** dimensionless regression slope of the paired depth shift `Z(S1) - Z(N2)` on shadow offset `(s - h)` in uniform GT floor scale across 12 rooms x 25 `(h, s)` poses (`S1` = real cast shadow; `N2` = identical room lighting with ball cast-shadow ray disabled; paired metres shift also available via `cast_shadow_pull`), alongside physical shadow-free `N1` and raw metric `S1`.
  - **Shadow-position lighting decomposition (`S1 = N2 + pull`):** OLS regression of `Z_ball` on `(s - h)` in `N2` vs `S1` (both 1D and 2-predictor native-space forms), separating non-shadow room-lighting drift (`N2` slope) from pure cast-shadow pull (`S1 - N2`).
  - **Multi-light (`S2a/b/c`), softness (`S3_hard/med/soft`), and bright-patch side check (`L`):** scored under the same paired readout against `N2`.
- **Experiment 2 (`exp2_metrics.py`):**
  - Front-surface median depth ratio `R = Z_far / Z_near` for retinal-size-matched spheres placed at near vs far corridor positions (`R_GT = 1.901` in the 4 corridors; `R_GT = 1.902` / `+90.2%` in the 6-stage ladder), with and without contact shadows (`log_mult = log(R_shadow) / log(R_noshadow)`).
  - ZoeDepth: the committed Exp 2 numbers (R = 1.129 floating, 1.507 with contact shadows) come from the original evaluation, which resized the raw output with bicubic interpolation. The unified wrapper in src/models (ZoeDepthImageProcessor.post_process_depth_estimation, as used in Exps 1, 3, 4, and 5) gives 1.190 and 1.560 on the same four corridors. The contact shadow gain is the same (about +0.37) and the conclusion does not change: ZoeDepth stays well below the true ratio of 1.901.

- **Experiment 3 (`exp3_metrics.py`):**
  - **SUN397 rotation probe & equal-step fine-tuning:** 30 real test photos (`15 indoor + 15 outdoor`) rotated across `0, 90, 180, 270 deg` plus 16-px room-blurred controls; evaluated via pooled circular `180 deg` preferred-light shift (`shift180`), per-photo median `|shift|`, `scene_share`, count of photos `> 90 deg`, scale-and-shift-invariant `Global 180 deg Error`, and `Upright r`. Equal-step rotation self-distillation trains `DA-V2-Small/Base/Large` for `10,000` steps x 3 seeds on `6,141` train / `400` held-out SUN397 photos.
  - **3D footprints & craters:** projective-plane depth residual curvature (for depth models) or ring-subtracted outward radial surface tilt `n_r` (for normal models) inside the footprint/crater mask vs surrounding ground ring, scored via binary dent-vs-bump accuracy and **`Flip180`** (180-deg illumination flip rate), plus cosine preferred-light angle `phi0`, `R^2`, and 180-deg rotation shift `sh180` across 40 scenes x 4 materials (`sand, plaster, mud, snow`) in `Cam A` (nadir), `Cam B` (oblique), and `256 x 256` horizon-free cropped `Cam B`, plus the 3D convex-sphere sanity check (`>= 90%` pass bar).
- **Experiment 4 (`exp4_metrics.py`):**
  - Across `24` static-ball layouts (`16` frames, unmirrored and horizontally mirrored averaged per layout), false motion amplitude `A_ref` (with 3 reference poles) and `A_noref` (bare floor) are normalized by real-motion gain `G` (`A / G`, `% of real ball motion`), alongside the static repeated-frame drift check (`<= 0.0022`).
- **Experiment 5 (`exp5_metrics.py`):**
  - Core `2 x 2` factorial within the `4 x 5` `(v, lambda)` clip grid (`16` frames per clip, `52` layouts across 4 worlds: `E1 Kersten Room`, `E2 Open Lawn`, `E3 Open Wood Plank`, `E4 Granite Cobblestone`).
  - Paired main effects (`bA` cast-shadow recession, `bB` opposing size growth) and interaction (`bAB`) with layout-level cluster bootstrap (10,000 resamples) and Holm-Bonferroni correction across the 14 models (`alpha = 0.05`).
---

## 4. Statistical Inference (`src/stats/bootstrap.py`)
- **Confidence intervals:** non-parametric percentile bootstrap with **10,000 resamples** over independent room/layout/scene units (`seed = 42`), reporting 95% CIs (`[2.5%, 97.5%]`).
- **Multiple comparisons:** Holm-Bonferroni step-down family-wise error control across all tested models per hypothesis family (`alpha = 0.05`).
- **Circular & permutation checks:** circular-mean angle estimators (`circular_mean_deg`) for Experiment 3 shading orientation, across-world omnibus permutation ANOVA (`perm_test_worlds_omnibus`, 10,000 permutations) for Experiment 5 floor heterogeneity, two-group permutation tests (`perm_test_two_group`), and paired sign-flip permutation tests (`paired_permutation_p`).
- **Stochastic diffusion models:** `Marigold`, `Marigold Normals`, `Lotus Normals`, and `DepthCrafter` are averaged over 3 independent random seeds per stimulus (`seeds = [0, 1, 2]` or `[42, 43, 44]`).
