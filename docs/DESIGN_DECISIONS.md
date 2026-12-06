# SHADE Design Decisions

This document summarizes the key methodological choices across Experiments 1 to 5 and the human study.

## Hypotheses

- **H1 (Experiments 1 and 2):** Models use cast shadows like people, but some get the effect from shading on the object instead. Evidence comes from the shadow-off control (`N2`), where Depth Anything models get 43 to 75% of the raw effect from shading on the ball, confirmed by the fully lit room (`N1`).
- **H2 (Experiments 3 and 4):** Models rely on 2D light-from-above and stationary-light shortcuts rather than inferring scene illumination or separating light motion from object motion.
- **H3 (Experiment 5):** Models combine cast-shadow and retinal-size cues in the expected directions while weighting shadows differently across 3D floor environments.

## Experiment 1: Cast Shadows (H1)

- **Controlled room lighting (9 natural conditions):** 12 architectural rooms path traced at 512x512 (64 samples) across 5 camera rays and 5 positions per ray (`2,700` posed PNGs + `60` empty room backgrounds). Conditions cover single key sun (`S1`), multi-light asymmetric sun rigs (`S2a` two lights, `S2b` three lights, `S2c` four lights), penumbra sharpness (`S3_hard` 0.5 deg, `S3_med` 10 deg, `S3_soft` 28 deg), a 16-panel wrap-around shadow-free room (`N1`), and the pixel-matched shadow-off control (`N2`).
- **Fixed light within each condition.** Within each condition the lights stay fixed. We use five camera rays at different image rows. Along each ray the ball starts on the floor, then rises and moves closer at four floating positions. We shrink its physical radius in proportion to distance so its centre and radius stay fixed in the image. Only the 20 floating poses per room enter the slope.
- **Shadow-off control (`N2`):** Uses the exact `S1` lighting and camera ray with `ball.visible_shadow = False` and composites the `S1` ball interior so ball pixels match `S1` (`0/255` eroded interior difference). Subtracting `N2` isolates pure cast-shadow pull from ball shading; `N1` independently confirms the ranking in 10 of 11 models.

## Experiment 2: Corridors (H1)

All 11 models receive RGB alone. Four predict metres directly. For the other seven, we fit a separate affine map per image from the prediction to known background depth (DA3 and Marigold) or inverse depth (DA-V2 and DPT). We exclude both spheres and a six-pixel margin, discard the largest 5% of fit residuals and refit. We invert calibrated disparity before measuring median depth inside each sphere mask eroded by three pixels. We average Marigold ratios across seeds 0, 1 and 2 within each corridor, then weight the four corridors equally.

The original DA3 evaluation fitted reference values from predictions. An earlier code release inverted a fit in the other direction. These regressions differ when predictions contain noise. Repeating both fits on the same seven calibrated models changed shadow-on Brunswik recovery by less than 0.88 percentage points in every case. Both fits reduced mean absolute error with shadows for all seven. The original fit reproduced all 16 published DA3 ratios within 0.00007. The four metric models require no background fit.

The expanded benchmark adds five models to the original six. The locked human study retains its original comparison group in [the survey benchmarks](../results/survey_v5_model_benchmarks.json). The extension is a separate model analysis.

### Model coverage across the five experiments

Experiments 1 and 2 use all 11 baseline image-depth checkpoints. Experiment 3 adds four normal estimators because local orientation distinguishes bumps from dents, plus three rotation-trained variants for a targeted intervention. Experiments 4 and 5 add the three video models to the same 11 image baselines. The normal estimators do not produce object distance. The rotation-trained variants could be evaluated for transfer as a separate ablation. Counting them in the baseline would overrepresent one architecture.


- **Calibrated corridors (`768x768`, 64 samples):** 4 PBR architectural corridors (`01_oak_parquet_gallery`, `02_travertine_courtyard`, `04_polished_terrazzo_hall`, `05_industrial_concrete_loft`) containing two retinal-size-matched spheres at a ground-truth depth ratio `R_GT = 1.901`.
- **Two conditions (`shadow off` vs `shadow on`):** `shadow off` uses the same control as Experiment 1 `N2`: identical corridor, lighting, and floor-level sphere placement, with only the balls' shadows switched off (`visible_shadow = False`). Remaining glossy floor reflections in Oak Parquet and Polished Terrazzo provide a weak floor cue even under `shadow off`.
- **Dual constancy ratios:** Every model and human measurement is reported as both the linear Brunswik ratio (`(R - 1) / (R_GT - 1)`, `% of truth`) and the logarithmic Thouless ratio (`ln(R) / ln(1.901)`).

## Experiment 3: Light From Above (H2)

- **Natural 3D footprints and craters (`512x512`, 40 samples):** 40 physically displaced reliefs (4 materials x 5 shape variants x 2 polarities) rendered from overhead (`Cam A`) and angled (`Cam B`) views, plus upright `256x256` horizon-free crops of `Cam B`. Each material has left and right footprints plus small, medium and large craters. Rendering every variant as a bump and a dent gives 4 × 5 × 2 = 40 scenes. The crop uses columns 128–383 and rows 256–511, zero-based.
- **Overhead vs angled protocols:** Overhead images have no natural gravitational up, so 24-direction sweeps and 180-deg image turns are physically natural. Angled views have a fixed ground plane and are evaluated upright only, measuring polarity flips between front light (`az = 0 deg`) and light from behind (`az = 180 deg`). Comparing overhead `Cam A`, upright cropped `Cam B`, and upright full `Cam B` cleanly separates local oblique surface tilt (97.3% of rescue) from the horizon background (2.7%).
- **Lambertian sphere sanity check:** All 18 checkpoints are screened on 48 Lambertian convex spheres (pass bar >= 90% convex). Models failing this check are flagged and excluded from the rescue-split summary.
- **Rotation fine-tuning on ordinary SUN397 photos:** `DA-V2-Small`, `DA-V2-Base`, and `DA-V2-Large` are fine-tuned for 10,000 steps (3 seeds, batch 16) on 6,141 ordinary upright and 180-deg rotated SUN397 photos, evaluated on 400 held-out ordinary photos. The footprint transfer test uses models saved after 10,000 steps for Small, 6,000 for Base and 4,500 for Large. The separate SUN397 comparison uses 10,000 steps and three seeds per size. Unequal training durations limit conclusions about the effect of model size on footprints.

## Experiment 4: Moving Light (H2)

- **Physically orbiting sun (`512x384`, 48 samples, 16 frames):** 24 layouts across 12 rooms (even layouts sweep down, odd layouts sweep up, each evaluated unmirrored and horizontally mirrored). A stationary ball sits in front of 3 fixed vertical reference poles (`light_ref`) or on a bare floor (`light_noref`) while the directional sun orbits smoothly, moving both the cast shadow and ball shading together.
- **Gain-normalized signed drift:** Apparent depth change is divided by each model's own real-motion gain `G` measured on a matched clip where the ball genuinely moves under fixed light. Values remain signed: positive indicates illusory drift with the shadow; negative indicates drift opposite to shadow motion.

## Experiment 5: Shadow vs Size (H3)

- **4x5 factorial grid across 4 worlds (`512x384`, 28 samples, 16 frames):** 52 layouts (`E1` 20, `E2` 12, `E3` 12, `E4` 8), 42 clips per layout (`2,184` clips). Each layout contains 20 cue combinations and one fixed-radius, real-motion calibration. Mirroring all 21 gives 42 clips per layout. The ball recedes and rises in the image. At each size trajectory, v controls how strongly the cast shadow appears by blending shadow-off and shadow-on radiance outside the ball. At v = 0 the evaluation restores the empty room or floor outside the ball. Core 2x2 orthogonal contrasts estimate shadow main effect `bA`, opposing retinal-size main effect `bB`, and interaction `bAB`, with Holm-Bonferroni correction across all 14 models for across-world heterogeneity.

## Human Study

- **Matched stimuli:** Part 1 tests the 4 Experiment 2 corridors under `shadow off` vs `shadow on` via method of adjustment on the near ball, reporting both Brunswik and Thouless ratios. Part 2 tests 32 balanced Experiment 3 footprint and crater trials (overhead upright/180-deg turns across 4 cardinal light directions plus upright angled front-vs-behind pairs). Experiments 1 and 5 have no matched human study.
