# Design Decisions: Why Each Experiment Is Built This Way (`CV8508`)

**Authors:** Arina Kharlamova, Guoran Hu, Abhishek Basu  
**Course:** CV8508  
**Date:** 2026-12-02  
**Source of Numbers:** Every quantitative claim and confidence interval in this document is copied directly from `FINAL_RESULTS.md`.

This document explains the scientific and engineering design behind every experiment in our benchmark suite (Experiments 1 to 5 and the Survey v4 human study). Each section lays out the perceptual question, the exact stimulus design and counts, the controls, the model roster, the readout and alignment math, the rejected design alternatives, and the limits of the design.

---

## Experiment 1: Cast-Shadow Depth Pull (H1)

### 1. Question and Human Illusion
Experiment 1 asks whether modern monocular depth networks use a floor cast shadow to pull a floating object in depth, and whether that pull comes from the cast shadow itself or from other directional lighting changes in the scene. It comes directly from the classic human **ball-in-a-box cast-shadow illusion** (Kersten, Knill, Mamassian, and Buelthoff, *Nature* 1996): when a stationary or rising sphere casts a shadow along a floor, human observers perceive the sphere as moving along the floor with the shadow rather than rising straight into the air.

### 2. Stimulus Design, Exact Counts, and Why Each Choice
- **What is rendered:** Twelve distinct procedural 3D indoor and courtyard rooms built in Blender 4.3 Cycles (physically based path tracing, procedural wood, stone, concrete, terrazzo, tile, and plaster shaders), containing a matte-to-satin sphere floating above the floor.
- **Exact counts:** `12` rooms x `10` lighting conditions (`S1`, `S2a`, `S2b`, `S2c`, `S3_hard`, `S3_med`, `S3_soft`, `N1`, `N2`, `L`) x `25` ball-height and shadow-position configurations (`5` elevations `e0..e4` x `5` target floor shadow distances `d0..d4`) = `3,000` ball renders, plus `5` empty background plates per room (`BG_S1`, `BG_S2a`, `BG_S2b`, `BG_S2c`, `BG_N1`) = **`3,060` rendered PNG images** total.
- **Why the ball moves along the camera line of sight:** Moving the ball along a camera viewing ray keeps its 2D image location and angular retinal size fixed while its true 3D height `h` and true depth change smoothly. If the ball moved vertically in world coordinates without staying on a viewing ray, its height in the image plane (a strong perspective cue) and its pixel size would shift across elevations, confounding the cast-shadow measurement.
- **How `N2` is made and why:** `N2` uses the exact same room, exact same camera, exact same ball position, and exact same directional key light as `S1`, with one single Cycles visibility flag toggled off on the sphere (`visible_shadow = False`). Because the directional key light still illuminates the room walls, floor, and the ball's own shaded side identically to `S1`, subtracting `N2` from `S1` (`S1 - N2`) cancels every non-shadow lighting cue (floor-bounce shading, specular highlights on the ball rim, and global room brightness gradient) and isolates the pure cast-shadow pull.
- **Why `12` rooms and `10` lighting conditions:** Twelve distinct rooms with varied floor textures, roughness, and wall layouts allow 10,000-resample room-level bootstrap confidence intervals and verify that the effect is not tied to one material. The ten conditions test a single sharp shadow (`S1`), two/three/four competing cast shadows (`S2a`, `S2b`, `S2c`), three shadow-edge blur radii (`S3_hard`, `S3_med`, `S3_soft`), two independent shadow-free baselines (`N1` and `N2`), and a bright-patch polarity check (`L`).

### 3. Controls and Why Each Exists
- **`N2` (pose-matched shadow-off baseline):** Holds directional lighting on the room and ball identical to `S1` while removing only the cast shadow. Regressing `N2` alone on shadow position `(s - h)` directly measures how much of a model's raw `S1` slope comes from non-shadow ball lighting (`+0.486` to `+0.760` for `DA-V2`/`DA3` relative models versus `+0.013` to `+0.183` for metric and diffusion models).
- **`N1` (physically shadow-free 16-light octagonal perimeter room):** Provides a fully physical lighting setup without toggling Cycles visibility flags, checking that glossy floor reflections in `N2` do not distort the baseline. Across all `240` floating renders in `12` rooms, whole-floor `p99` darkening has median `0.52%` (`237/240 <= 2.0%`, max `2.28%`), and `S1 - N1` agrees within 95% CIs with `S1 - N2` for `10/11` models.
- **`S2a / S2b / S2c` (2, 3, and 4 lights):** Tests whether models integrate multiple physical shadows rather than blindly snapping to any dark spot. Adding competing shadows attenuates pure pull across metric and diffusion models (`Depth Pro 0.856 -> 0.656`, `MoGe-2 0.757 -> 0.500`, `Metric3D v2 0.539 -> 0.347`, `ZoeDepth 0.792 -> 0.473`, `Marigold 0.460 -> 0.102`).
- **`S3` (hard, medium, soft shadow radius):** Verifies that shadow pull is not an artifact of razor-sharp shadow borders; pull stays positive across all blur levels (`Depth Pro 0.850 / 0.819 / 0.853`, `MoGe-2 0.756 / 0.764 / 0.781`).
- **`L` (bright floor patch vs `N2`):** Polarity side check testing whether a model responds specifically to dark occlusion or to any high-contrast floor blob. Metric models reject bright patches (`Depth Pro +0.009`, `MoGe-2 -0.004`, `Metric3D v2 -0.025`, except `ZoeDepth +0.465`), while relative and diffusion models still follow them (`+0.074` to `+0.469`).

### 4. Models and Why This Set
Experiment 1 evaluates all **`11` single-image depth models** spanning three families: `6` relative models (`DA-V2-Small`, `DA-V2-Base`, `DA-V2-Large`, `DA3-Large`, `DA3-Mono-Large`, `DPT-Large`), `4` metric 3D models (`Depth Pro`, `MoGe-2`, `Metric3D v2`, `ZoeDepth`), and `1` diffusion depth model (`Marigold`, 10-member 4-step ensembles across 3 seeds). Video models require multi-frame clips and surface-normal models do not output floor-to-ball distance, so neither applies to static depth pull.

### 5. Output Readout, Alignment, Masks, and Metric Choice
- **Mask and readout:** Ball depth `z_ball` is read as the median depth over an eroded interior sphere mask (avoiding boundary interpolation bleed), anchored to the floor depth at the sphere's bottom-edge vertical contact point `y_bot` in uniform ground-truth floor metres.
- **Why relative models need alignment and metric models use metres:** Relative models output scale- and shift-ambiguous inverse depth (disparity) or affine depth in arbitrary units. Comparing `S1` against `N2` or comparing models on the same physical scale requires fitting an affine map on the static unshadowed room background pixels (`a * P + b_0 ~ 1 / F_GT` prior to inversion for disparity models; `a * P + b_0 ~ F_GT` for affine-depth models). Metric models already output calibrated depth in metres, so we report both uniform GT floor-scaled pull (for direct cross-family comparison) and raw metric pull (`Depth Pro +0.564`, `MoGe-2 +0.982`, `Metric3D v2 +0.385`, `ZoeDepth +0.239`).
- **Measure (`w_s`):** Regressing `z(S1) - z(N2)` on shadow displacement `(s - h)` gives a dimensionless pull weight `w_s` where `0` means zero cast-shadow influence and `1` means the predicted ball depth follows the floor shadow one-for-one. By linearity, the 1D raw `S1` slope splits cleanly into `1D N2 lighting slope + pure cast-shadow pull w_s(S1 - N2)`.

### 6. Alternatives Considered and Rejected
- **Using a bright floor patch alone as the main control:** Rejected because a bright glowing patch on a floor is physically unnatural and alters local contrast polarity differently from shadow removal; `N2` and `N1` directly test shadow absence under realistic lighting, leaving `L` as a targeted polarity side check.
- **Evaluating raw `S1` regression without subtracting `N2`:** Rejected as the sole metric because directional room lighting moves with the light source; without subtracting `N2`, non-shadow shading and floor-bounce cues on the ball inflate relative models' apparent shadow slope (`43-75%` of their raw 1D `S1` slope comes from `N2`).
- **2D painted shadows on flat sprites:** Rejected because real cast shadows interact with surface roughness, ambient occlusion, and perspective foreshortening; Cycles path tracing produces physically consistent shadow geometry and penumbrae.

### 7. Limits
In `S2c` (4 lights), the darkest cast shadow coincides with the shadow nearest to the ball on floating poses (`j = 1..4`: `max |s_near - s_dark| = 0.000 m`; on resting poses `j = 0`: `max = 0.227 m`), so `S2c` separates average-shadow tracking from darkest/nearest tracking on floating poses without separating darkest from nearest. In addition, `N2` retains subtle glossy floor reflections of the sphere in shiny rooms (`Oak`, `Terrazzo`), which is why `N1` is reported alongside `N2`.

---

## Experiment 2: Shadow-vs.-Size Cue Combination Across 3D Worlds (H3)

### 1. Question and Human Illusion
Experiment 2 tests Hypothesis 3: how depth models combine two conflicting depth cues (a receding floor cast shadow pulling the ball away versus an expanding ball retinal size pulling the ball nearer), and whether each model uses one universal cue-combination rule across scenes or shifts its cue weights depending on the 3D environment. It extends Kersten, Mamassian, and Knill (*Perception* 1997), who pitted a moving cast shadow against changing object size to measure Bayesian cue combination in human depth perception.

### 2. Stimulus Design, Exact Counts, and Why Each Choice
- **What is rendered:** Sixteen-frame Cycles video clips in which a sphere rises in the image plane along a perspective ground surface while its cast-shadow speed (`v`) and its retinal size growth (`lam`) are varied independently across four visually distinct 3D environments: `E1 Kersten Room` (enclosed matte/wood interior), `E2 Open Lawn` (outdoor textured grass), `E3 Open Wood Plank` (open deck with strong linear perspective), and `E4 Granite Cobblestone` (high-frequency outdoor stone).
- **Exact counts:** `52` distinct spatial layouts (`E1: 20`, `E2: 12`, `E3: 12`, `E4: 8`) x `20` factorial cells (`4` shadow speeds `v in {0, 0.2, 0.5, 1.0}` x `5` size slopes `lam in {-1, 0, +0.5, +1.0, +1.5}`) plus `1` real-motion calibration clip (`cal_real`) per layout, each rendered both unmirrored and horizontally mirrored (`21 x 2 = 42` clips per layout) x `16` frames = **`2,184` clips (`34,944` frames)** total.
- **Why the no-shadow clips (`v = 0`) are composited onto the empty background plate:** In a path tracer, placing a sphere above a floor with `visible_shadow = False` still modifies indirect light bounce and glossy reflections on the floor pixels beneath it. Compositing the exact anti-aliased ball mask onto the clean empty background plate guarantees `0/255` pixel invariance on both the untouched floor and the ball interior, giving a mathematically pure zero-shadow baseline (`v = 0`).
- **Why a `4 x 5` grid and which cell is the core:** A single conflict point cannot distinguish linear cue addition from threshold saturation or non-linear interaction. Sweeping four shadow speeds (`v in {0, 0.2, 0.5, 1.0}`) against five size slopes (`lam in {-1, 0, +0.5, +1.0, +1.5}`) maps the entire response surface while cleanly embedding the **core `2 x 2` factorial** at `(v in {0, 1.0}) x (lam in {0, +1.0})`, where the core conflict cell **`(v = 1.0, lam = +1.0)`** pits full shadow recession directly against full opposing ball expansion.

### 3. Controls and Why Each Exists
- **No-cue baseline cell `(v = 0, lam = 0)`:** Measures the pure height-in-the-image baseline `b0` when neither shadow nor size change is present. Because the ball rises vertically in the image along a receding ground plane, `b0` is strongly positive (`+0.40` to `+0.87`) for `12/14` models; subtracting `y(0, 0)` cleanly removes height-in-image bias from `bA` and `bB`.
- **Real-motion calibration clip (`cal_real`):** A physically receding sphere with consistent shadow and size supplies each layout's real-motion scale gain `G`, normalizing all factorial responses into fractions of true physical recession.
- **Unmirrored and horizontally mirrored pairs:** Averaging each layout across its unmirrored and left-right mirrored clip cancels any directional left-right bias in pretrained backbones.
- **No-cue threshold-crossing bias diagnostic (`theta_p`):** Evaluates calibrated neutral recession thresholds (`DA-V2-Large 0.747`, `VDA-Large 0.733`, `MoGe-2 0.833`, `ZoeDepth 0.715`, `Depth Pro 0.643`) on the four core clean cells to quantify how strongly height-in-the-image alone pushes binary recession decisions (`54.8%` for `DA-V2-Large`, `79.8%` for `MoGe-2`, `80.8%` for `Depth Pro` at `v=0, lam=0`) versus adding the shadow under size conflict (`DA-V2-Large 17.3% -> 99.0%`, `VDA-Large 7.7% -> 89.4%`, `ZoeDepth 14.4% -> 56.7%`).

### 4. Models and Why This Set
Experiment 2 evaluates **all `14` depth models** (`11` single-image depth models run frame-by-frame plus `3` temporal video depth models: `VDA-Small`, `VDA-Large`, and `DepthCrafter` across 3 seeds). Multi-frame `16`-frame clips put single-image and video models on identical visual inputs; surface-normal models are omitted because they do not output 3D translation in depth.

### 5. Output Readout, Alignment, Masks, and Metric Choice
- **Alignment and masks:** For each clip, the eroded ball interior depth is tracked over frames `t = 0..15`. Relative and video models output uncalibrated inverse depth or affine depth that drifts in scale across frames if unaligned, so we align each clip to the untouched static background pixels (`per_frame_affine` to `1 / Z_bg` for disparity models prior to inversion, or linear `Z_bg` for affine depth), while metric models are read directly in metres (and also cross-checked with linear-Z normalization).
- **Continuous factorial decomposition:** Let `y(v, lam)` be the normalized end-to-start depth change divided by layout calibration gain `G`. From the four core corners we compute exact orthogonal effects per layout:
  - Baseline height-in-image effect: `b0 = y(0, 0)`
  - Pure shadow pull: `bA = y(1, 0) - y(0, 0)` (strictly positive in `14/14` models, `+0.094` to `+1.020`)
  - Pure opposing size pull: `bB = y(0, 1) - y(0, 0)` (strictly negative in `14/14` models, `-0.100` to `-0.371`)
  - Shadow x size interaction: `bAB = [y(1, 1) - y(0, 1)] - [y(1, 0) - y(0, 0)]` (CI > 0 in `8/14` models)
- **Formal H3 test:** Across the 4 worlds (`E1..E4`), a layout-level omnibus permutation test with Holm-Bonferroni family-wise correction across all `14` models tests whether each cue weight varies by world (`12/14` models survive on `bA`, `p_holm <= 0.0186`; `3/14` on `bB`; `1/14` on `bAB`).

### 6. Alternatives Considered and Rejected
- **Binary logistic "shadow wins %" as the primary metric:** Rejected as the primary measure because a binary threshold conflates continuous shadow weight with baseline height-in-image offset (`b0`): a model with high `b0` crosses a fixed recession threshold on most clips even with modest `bA`. Reporting continuous `b0, bA, bB, bAB` alongside the threshold-crossing diagnostic separates baseline bias from true cue weights cleanly.
- **Global single-affine alignment across all 16 frames for relative/metric comparison:** Rejected as the sole readout because static background scale can shift slightly when a large bright object grows on open grass (`E2`); per-frame static-background alignment isolates object motion from global frame-scale jitter.
- **Testing only one enclosed room:** Rejected because H3 explicitly asks whether cue weights transfer across 3D environments; four contrasting indoor and outdoor worlds are necessary to expose scene-dependent weight shifts.

### 7. Limits
**The grid uses shadows moving away only** (`v >= 0` receding trajectories), so it does not test approaching shadow motion symmetrically. Baseline `b0` is strongly positive (`+0.40` to `+0.87`) for `12/14` models due to perspective vertical image rise, though `bA` and `bB` subtract `b0` cleanly. Two degenerate calibration layouts (`G < 0.05`) are excluded for `DA3-Large` (`n = 50`) and one for `DepthCrafter` (`n = 51`).

---

## Experiment 3: Moving Light, Stationary Ball

### 1. Question and Human Illusion
Experiment 3 asks whether temporal attention in video depth models can distinguish a **moving light source** from a **moving object** when stationary landmarks in the room show that the light is sweeping across the floor. In human vision (Kersten et al., 1996; Mamassian, Knill, and Kersten, *Trends in Cognitive Sciences* 1998), observers suppress illusory object motion when other shadows in the scene move coherently, attributing the shadow trajectory to a moving light rather than a moving ball.

### 2. Stimulus Design, Exact Counts, and Why Each Choice
- **What is rendered:** Sixteen-frame Cycles clips of a **completely stationary floating sphere** above a textured ground while its cast shadow sweeps smoothly across the floor, in two paired scene conditions: **bare floor** (`light_noref`) and **+3 stationary reference poles** (`light_ref`) whose own cast shadows sweep synchronously with the ball's shadow. Two lighting variants are rendered across the exact same `24` layouts:
  1. **Main result (Pure Moving Cast Shadows):** The sphere's own shading is held strictly invariant (`0/255` pixel difference inside the ball across all 16 frames) while the floor cast shadows sweep physically, isolating cast-shadow inference from changing highlights on the ball.
  2. **Side result (Orbiting Sun):** A single physical sun light orbits the scene so both cast shadows and surface shading on the ball move together.
- **Exact counts:** `24` Cycles layouts x `3` clip types (`ball` real-motion calibration, `light_noref`, `light_ref`) x `16` frames = `1,152` base frames (`72` clips), evaluated both unmirrored and horizontally mirrored = **`144` clips (`2,304` frames)** per lighting variant (`288` clips / `4,608` frames across both variants).
- **Why +3 reference poles in Exp 3:** On a bare floor, a sweeping shadow underneath a sphere is physically ambiguous even for an ideal 3D observer (the ball could be drifting while the light stays still, or the light could be moving while the ball stays still). Adding three tall, rigidly grounded stationary vertical poles whose shadows sweep across the floor in exact phase with the ball's shadow breaks the ambiguity completely: any system performing 3D scene-level lighting inference has an unmistakable cue that the light source is moving and the ball is stationary.

### 3. Controls and Why Each Exists
- **Real-motion calibration clip (`ball`):** Moves the sphere physically across the exact same depth span while the light stays fixed, yielding each model's true motion gain `G` (`0.488` for `DepthCrafter`; `0.657-1.124` for the other `13` models). Without dividing false motion `A` by `G`, a temporally over-smoothed video model that barely responds to real motion would look spuriously accurate.
- **Bare-floor (`light_noref`) vs `+3 poles` (`light_ref`) pair:** Measures how much false motion drops when coherent reference shadows are added (`VDA-Large` drops `-27.2 pp` from `+47.8%` to `+20.6%`; `MoGe-2` drops from `+41.2%` to `+14.7%`; `Depth Pro` from `+40.1%` to `+17.2%`; `Metric3D v2` from `+21.0%` to `+10.9%`).
- **Static repeated-frame drift check:** Feeds a frozen single frame repeated `16` times through every video model to confirm temporal drift is negligible (`<= 0.0022` under global background alignment: max `0.00214` orbiting sun, `0.00153` pure moving shadows).
- **Unmirrored and horizontally mirrored pairs:** Cancels directional sweep asymmetries per layout.

### 4. Models and Why This Set
Experiment 3 evaluates **all `14` depth models** (`11` single-image models run frame-by-frame + `3` video models: `VDA-Small`, `VDA-Large`, `DepthCrafter` across 3 seeds). Including all `11` single-frame models alongside all `3` video models directly tests whether video temporal attention confers a genuine advantage over strong single-frame metric 3D models.

### 5. Output Readout, Alignment, Masks, and Metric Choice
- **Alignment and readout:** Relative and video models are aligned globally across the clip to static unshadowed background pixels; metric models are read in metres. From the 16-frame eroded-ball depth trajectory we compute signed illusory depth excursion `A` along the shadow sweep direction and divide by the model's real-motion excursion `G` on the matched `ball` clip, yielding normalized false motion **`A_ref / G` (`%`)** with `95%` bootstrap CIs over the `24` layouts.
- **Why normalize by `G`:** A model predicting a nearly constant map across time achieves small raw `A` only by failing to track real motion. Normalizing `A / G` exposes `DepthCrafter`'s trade-off immediately: its low `+8.0%` false motion accompanies halved real-motion sensitivity (`G = 0.488`), whereas single-frame metric models (`Metric3D v2 +10.9%`, `MoGe-2 +14.7%`, `Depth Pro +17.2%`) achieve full real-motion gain (`G = 1.057-1.096`) and still beat both `VDA-Large (+20.6%, G = 0.833)` and `VDA-Small (+25.9%, G = 0.657)`.

### 6. Alternatives Considered and Rejected
- **Using an orbiting sun alone without the pure moving-shadow variant:** Rejected as the sole primary stimulus because moving specular/diffuse shading on the sphere itself creates opposite-sign depth shifts on downward versus upward sweeps (`VDA-Large +7.1% / -14.4%`, `Depth Pro -20.1% / +16.2%`) that cancel toward zero in a pooled mean, masking pure cast-shadow illusion. Pure moving shadows cleanly isolate the shadow cue while orbiting sun serves as a realistic side check.
- **Reporting unnormalized false depth shift `A` without `G`:** Rejected because it unfairly rewards under-responsive video models with compressed temporal range.

### 7. Limits
`DepthCrafter`'s low normalized false motion (`+8.0%`) in pure moving shadows must always be interpreted alongside its low real-motion gain (`G = 0.488`). In the orbiting-sun side result, opposing sweep directions cancel in the pooled mean for several models (`Metric3D v2 -0.3%`, `DA-V2-Large -1.1%`, `Depth Pro -2.2%`, `VDA-Large -3.5%`), while other models reverse sign (`MoGe-2 -20.2%`, `DA-V2-Base -22.9%`, `DA3-Mono-Large -24.4%`).

---

## Experiment 4: Light-from-Above Prior, Rotation Fine-Tuning, and 3D Surface Relief (H2)

### 1. Question and Human Illusion
Experiment 4 tests Hypothesis 2: whether depth and surface-normal networks tie their **light-from-above shading prior** to the top of the 2D camera frame ("screen-locked") or to scene gravity, whether rotation fine-tuning can break that screen lock, and whether the same shading prior flips real 3D concave footprints and craters into convex bumps when illuminated from below. It draws directly on human shape-from-shading psychophysics (Ramachandran, *Nature* 1988; Howard, Bergstrom, and Ohmi, *Perception* 1990; Adams, Graf, and Ernst, *Nature Neuroscience* 2004), including the classic **crater illusion** where upside-down photographs of moon craters or footprints in sand pop out as bumps.

### 2. Stimulus Design, Exact Counts, and Why Each Choice
Experiment 4 has two complementary parts: (A) real SUN397 photographs with zero-shot evaluation and equal-step rotation fine-tuning, and (B) 3D Cycles footprints and craters across viewing angles.

- **Part A (Real SUN397 photographs + rotation fine-tuning):**
  - **What is used and exact counts:** `30` SUN397 test photographs (`15` indoor + `15` outdoor) rotated in `90`-degree steps (`0, 90, 180, 270 deg` = `120` test views), plus a `16`-px Gaussian-blurred room control; for rotation fine-tuning, `6,141` training photos and `400` validation photos from disjoint SUN397 shards (`min L1 = 17.39/255` pixel distance from every test photo), trained across `3` DA-V2 capacities (`Small 24.8M`, `Base 97.5M`, `Large 335.3M`) x `3` random seeds = **`9` equal-budget checkpoints** (`10,000` steps, batch `16`, LR `1e-5` backbone / `1e-4` head).
  - **Why real photos turned by 90-degree steps:** Rotating a real indoor or outdoor photograph by exact multiples of `90 deg` requires zero pixel interpolation blur and rotates every scene-level gravity cue (walls, floors, ceilings, sky, furniture) cleanly by `90 / 180 / 270 deg` while leaving the 2D image top fixed. A model that uses scene gravity should rotate its preferred lighting direction `phi` by `180 deg` on upside-down photos; a screen-locked model stays near `0 deg` shift.
  - **Why the 16-px room-blur control:** Blurring the surrounding scene while probing local shading separates coarse global layout cues from crisp local shading gradients. Zero-shot `DA-V2-S/B/L`, `DSINE`, and `MoGe-2 Normals` already stay screen-locked on sharp photos (`pooled shift -5.1` to `+5.3 deg`, `0/30` to `5/30` photos `> 90 deg`), and under `16-px` Gaussian blur their gravity share remains `0.01-0.15`, confirming that zero-shot models barely link local shading to global scene orientation.

- **Part B (Exp 4, footprints and craters):**
  - **What is rendered and exact counts:** `40` Cycles 3D surface reliefs (`4` materials: sand, plaster, mud, snow x `5` relief templates [left footprint, right footprint, small/medium/large crater] x `2` true signs [concave dent vs convex bump]).
    - **Core benchmark (`el = 35 deg`):** `40` scenes x `2` cameras (`Cam A` nadir, `Cam B` oblique) x `2` azimuths (`0 deg` top, `180 deg` bottom) = `160` base renders, evaluated at `rot = 0` and `rot = 180 deg` (`320` scored views).
    - **Horizon-free cropped Cam B control:** `40` scenes x `2` azimuths = `80` relief-only `256 x 256` crops from `Cam B` (zero horizon, sky, fence, or walls visible) x `2` rotations (`0, 180 deg`) = `160` views (GT depth `80/80 = 100.0%`).
    - **Full azimuth and elevation sweep:** `40` scenes x `2` cameras x `3` elevations (`20, 35, 50 deg`) x `24` azimuths = **`5,760` base renders**, evaluated across `4` image rotations (`0, 90, 180, 270 deg` = `23,040` views).
    - **Convex-sphere sanity check:** `48` Cycles convex sphere renders across the four materials and light angles (verified `>= 90%` convex recovery threshold).
  - **Why footprints and craters:** Unlike synthetic spheres or flat discs, footprints and craters are everyday asymmetric 3D concave/convex indentations with recognizable rim silhouettes and self-shadowing where the human light-from-above illusion is famously vivid and unambiguous.
  - **Why 4 materials (sand, plaster, mud, snow):** Sand (granular diffuse), plaster (matte architectural), mud (wet glossy highlights), and snow (high-albedo subsurface/soft contrast) test whether lighting inversions persist across widely different reflectance, albedo, and micro-texture regimes rather than one shader.
  - **Why the 35-degree light elevation (with 20 and 50 degrees in the full sweep):** At `35 deg` elevation, directional grazing light produces crisp shaded/lit rim pairs and moderate self-cast shadows inside every dent without either washing out relief contrast (high noon) or plunging the entire depression into black shadow (extreme grazing). Sweeping `20, 35, 50 deg` confirms the cosine preferred-light angle `phi0` holds across elevations.
  - **Why Cam A (nadir), Cam B (oblique), and the horizon-free `256 x 256` crop:** Overhead nadir `Cam A` removes perspective foreshortening and rim occlusion, creating maximum shading ambiguity so the light-from-above prior dominates (`48.6%` mean `180 deg` flip across the 10 sphere-passing baseline models; `DA-V2-Large 80.0%`, `DA3-Mono-Large 77.5%`). Oblique `Cam B` adds both local oblique 3D geometry (foreshortened elliptical rims, asymmetric wall occlusion) and global upright cues (horizon, walls, sky), cutting flips sharply (`28.6%`). The **horizon-free `256 x 256` cropped Cam B** strips away all sky, walls, and horizon while preserving the oblique viewing angle, cleanly isolating the two mechanisms: `Cam A 48.6% -> Cropped Cam B 33.6% -> Full Cam B 28.6%` proves **`75.0%` of the oblique rescue comes from local oblique surface geometry and `25.0%` from horizon context**.

### 3. Controls and Why Each Exists
- **Balanced concave dents vs convex bumps (`20` each):** Guarantees a constant-sign bias (always predicting "dent" or always predicting "bump") scores exactly `50%` accuracy and `0%` `180 deg` flip rate.
- **Convex-sphere sanity check and raw-sign verification:** To validate local relief sensitivity prior to interpreting relief flips, every model is tested on `48` unambiguous convex spheres (`>= 90%` threshold) and raw metric sign is verified on known bumps (`far > near`). Five models fail the `90%` sphere bar (`ZoeDepth 0.0%`, `Marigold Normals 20.1%`, `Marigold 38.9%`, `Depth Pro 47.9%`, `Lotus Normals 55.6%`) and are flagged explicitly; raw-sign checks confirm `ZoeDepth` and `Depth Pro` use the correct metric depth sign (`far > near`) and fail due to weak local convexity recovery rather than sign inversion.
- **Upright fidelity check (`upright r`) during rotation fine-tuning:** Confirms fine-tuned checkpoints preserve upright depth quality (`r = 0.9955-0.9970`) and cut global `180 deg` error by `-55%` to `-62%` while local shading remains screen-locked (`-12.81 / -8.68 / +0.74 deg`, `0/9` runs passing `90 deg`).

### 4. Models and Why This Set
- **SUN397 photos:** `7` zero-shot baselines (`DA-V2-Small/Base/Large`, `DA3-Large`, `DA3-Mono-Large`, `DSINE`, `MoGe-2 Normals`) plus `9` equal-step fine-tuned DA-V2 runs (`3` capacities x `3` seeds) isolate capacity scaling cleanly within one architecture family.
- **Footprints and craters (`18` models):** All `11` single-image depth models + `4` surface-normal models (`DSINE`, `MoGe-2 Normals`, `Marigold Normals`, `Lotus Normals`) + `3` rotation-fine-tuned checkpoints (`DA-V2-S/B/L (RotFT)`). Static reliefs allow direct comparison across depth and normal predictors and test whether SUN397 rotation fine-tuning transfers to 3D reliefs.

### 5. Output Readout, Alignment, Masks, and Metric Choice
- **SUN397 photos:** Local shaded patches are probed across rotations to measure the circular preferred-light shift `shift180` (pooled across photos and per-photo median `|shift|`), `scene_share` (fraction of lighting shift tracking scene rotation), and global `180 deg` depth error under scale-and-shift-invariant L1 (`ssi_loss`, median/MAD normalized).
- **Footprints and craters:** For depth models, a projective reference plane is fitted to the untouched outer ground ring surrounding the relief and subtracted to obtain detrended signed relief curvature `K` inside the relief mask (so relative disparity models need only sign-consistent linear ordering, while metric models use metres directly). For surface-normal models, ring-subtracted radial surface tilt (`n_r`) directly yields convex (`+`) vs concave (`-`) polarity without needing depth integration. Across `24` azimuths, fitting a cosine curve yields preferred overhead angle `phi0`, `R^2`, and `180 deg` rotation shift `sh180`; on core `rot=0/180` pairs, `Flip180` measures the percentage of reliefs whose predicted convexity reverses sign when the image is rotated `180 deg`.

### 6. Alternatives Considered and Rejected
- **Training rotation fine-tuning with unequal step budgets across model sizes:** Rejected for the SUN397 scaling test because fewer optimizer steps on larger models confounds parameter count with training budget; fixing `10,000` steps, batch `16`, and identical learning rates across `3` seeds per scale isolates capacity cleanly.
- **Testing overhead nadir reliefs alone without oblique views and crops:** Rejected because nadir views alone cannot test whether 3D geometric perspective cues override the 2D light-from-above prior; pairing `Cam A`, `Cam B`, and `Cropped Cam B` pinpoints the `75%` local oblique geometry vs `25%` horizon split.
- **Silently excluding models that fail the convex-sphere check:** Rejected because reporting all `18` models with explicit sphere-check flags makes model weaknesses (such as `ZoeDepth`'s flat local relief response) transparent rather than hidden.

### 7. Limits
Five of `18` models fail the `90%` convex-sphere sanity check (`ZoeDepth 0.0%`, `Marigold Normals 20.1%`, `Marigold 38.9%`, `Depth Pro 47.9%`, `Lotus Normals 55.6%`) and are flagged explicitly. On `Cam B`, `10-14` frames out of `160` (high-albedo snow/plaster) produce flat ReLU outputs for `DA-V2-S/B (RotFT)` (`0` for `DA-V2-L (RotFT)`) and are excluded as invalid frames rather than scored as zero. Finally, the three rotation-fine-tuned checkpoints evaluated on the 40 footprints (`da2_{small,base,large}_rotft_fp16.pt`) were trained for `10,000 / 6,000 / 4,500` steps, whereas the dedicated SUN397 capacity-scaling study uses matched `10,000` steps across `3` seeds per scale.

---

## Experiment 5: Calibrated Corridor Size Scaling and Contact-Shadow Grounding

### 1. Question and Human Illusion
Experiment 5 tests **Emmert's law / corridor size constancy** (Ponzo and corridor illusions, Murray, Boyaci, and Kersten, *Nature Neuroscience* 2006): when two spheres subtend the exact same angular size on the retina (`34.42 px` vs `34.05 px`) inside a perspective hallway, one near and one far, humans perceive the far sphere as physically much larger only when depth cues anchor it to the far floor. We ask whether metric 3D depth models recover the exact physical distance ratio `R_GT = 1.901` (`+90.2%`) and which visual cues (background perspective vs floor contact shadows) drive that scaling.

### 2. Stimulus Design, Exact Counts, and Why Each Choice
- **What is rendered:**
  1. **Calibrated 3D Cycles corridors:** Four distinct perspective hallways (`01_oak_parquet_gallery`, `02_travertine_courtyard`, `04_polished_terrazzo_hall`, `05_industrial_concrete_loft`), each rendered in `3` conditions (`empty`, `floating` spheres without contact shadows, `contact shadow` spheres grounded on the floor) = **`12` native renders**.
  2. **6-Stage Control Ladder:** `30` calibrated pasted-sprite stimuli spanning six progressive stages of 3D context, each with and without contact shadows (`4 Blank`, `6 Scrambled`, `4 Ponzo`, `4 Wireframe`, `4 Clay`, `8 PBR Hall`), matched to the exact geometry of the corridor (`R_GT = 1.902` / `+90.2%`).
- **Why matched image size (`34.42 px` vs `34.05 px`) and front-surface distance (`3.275 m` vs `6.225 m`):** True 3D sphere radii (`0.1463 m` near vs `0.2781 m` far) are chosen in exact proportion to their centre distances (`3.387 m` vs `6.441 m`, ratio `1.902`) so both spheres project to identical retinal pixel radii (`34.42 px` vs `34.05 px`). Any model predicting a depth ratio above `1.0` therefore cannot rely on retinal size and must infer distance strictly from perspective and grounding cues. Measuring ground-truth depth on the eroded visible front surfaces (`z_near = 3.275 m`, `z_far = 6.225 m`, `R_GT = 1.901`; uneroded `3.282 / 6.239 m`) matches exactly what a camera-facing depth estimator observes (the front hemisphere, not the unseen sphere centre).
- **Why the 6-stage ladder:** Native corridors contain simultaneous wall perspective, rich PBR textures, lighting, and floor reflections (in glossy Oak Gallery, reflections alone partially ground floating spheres: `Depth Pro R_noshadow = 1.888` vs `1.204` in matte Concrete Loft). The 6-stage pasted-sprite ladder strips away floor reflections and adds scene cues step by step (`Blank` -> `Scrambled` -> `2D Ponzo` -> `3D Wireframe` -> `Shaded Clay` -> `Full PBR Hall`), isolating exactly how much scaling comes from 2D lines, 3D geometry, PBR shading, and contact shadows (`Depth Pro PBR Hall +6.4% -> +90.3%`; `MoGe-2 +0.7% -> +85.3%`; `Metric3D v2 +27.9% -> +79.8%`).

### 3. Controls and Why Each Exists
- **`Blank` and `Scrambled` ladder stages:** Verify that a model does not hallucinate depth scaling from sphere screen position or a shadow blob pasted onto an unstructured background (`Depth Pro` stays within `+0.7%` to `+3.3%`, `MoGe-2` within `-1.1%` to `+5.6%`). By contrast, `Metric3D v2` jumps to `+26.7%` on `Blank +shadow` (absent on `Scrambled +shadow` at `-0.1%`), revealing a subtle shadow-prior shortcut even without perspective context.
- **Floating vs `+contact shadow` paired renders:** Isolates floor-contact grounding from all static corridor geometry.

### 4. Models and Why This Set
Experiment 5 evaluates all **`4` metric 3D models** (`Depth Pro`, `MoGe-2`, `Metric3D v2` with exact Blender `fx = 787.3 px`, `ZoeDepth`) on both native corridors and the 6-stage ladder, plus **`2` background-aligned relative comparators** (`DA3-Large`, `DA3-Mono-Large`) in native corridors. Relative models cannot define a scale-free distance ratio `z_far / z_near` without knowing corridor floor depth, whereas metric models make a direct zero-calibration physical prediction in metres.

### 5. Output Readout, Alignment, Masks, and Metric Choice
- **Readout:** Median predicted depth inside the eroded near-sphere mask (`z_near`) and eroded far-sphere mask (`z_far`), forming the physical distance ratio **`R = z_far / z_near`** (or percent scaling `(R - 1) x 100%`, where physical truth is `R_GT = 1.901` in native corridors and `R_GT = 1.902 / +90.2%` on the 6-stage ladder).
- **Why metric models use metres directly:** Because `R = z_far / z_near` is sensitive to any additive shift `b_0`, an unaligned relative depth map has an undefined ratio. Metric models (`Depth Pro 1.941`, `MoGe-2 1.855`, `Metric3D v2 1.808`, `ZoeDepth 1.507`) produce `R` directly in raw metres; `DA3-Large` (`1.822`) and `DA3-Mono-Large` (`2.022`) are evaluated in corridors via background affine alignment to GT corridor depth.

### 6. Alternatives Considered and Rejected
- **Testing only photorealistic corridors without the 6-stage ladder:** Rejected because native glossy floors leak reflection cues and bundle 2D perspective, 3D geometry, and PBR texture together; the 6-stage ladder decomposes those cues cleanly and pairs directly with Survey v4 Part 1.
- **Evaluating relative models on `Blank` and `Scrambled` stages:** Rejected because those stages have no ground-truth 3D corridor background to fit a shift parameter `b_0`, making `z_far / z_near` mathematically undefined for shift-ambiguous models.

### 7. Limits
In native corridors, glossy floor reflections in Oak Gallery partially ground floating spheres (`Depth Pro R_noshadow = 1.888` vs `1.204` in matte Concrete Loft), which the reflection-free 6-stage ladder resolves. `ZoeDepth` systematically compresses corridor depth (`1.507`, `-20.7%` vs GT; PBR Hall `+31.7%`), and `Metric3D v2` exhibits a `+26.7%` jump on `Blank +shadow`.

---

## Human Study (`Survey v4`, `cycles-size-task-v4`)

### 1. Question and Human Illusion
The human study directly benchmarks human observers against our 21-checkpoint model suite on the exact same calibrated stimuli from **Exp 5 (Part 1: corridor size scaling)** and **Exp 4, footprints and craters (Part 2: light-from-above relief inversions)**. Rather than citing textbook illusions qualitatively, it enables trial-for-trial human-vs-model comparison on identical pixels.

### 2. Stimulus Design, Exact Counts, and Why Each Choice
- **Live interface:** `https://incandescent-hotteok-387c0c.netlify.app` (status: **Data collection ongoing**, `N = 0` valid exports on disk; pre-registered target `N >= 20`).
- **Part 1 (Size Matching / Exp 5, `35` trials):** `2` practice trials + **`30` calibrated 6-stage ladder main trials** (`4 Blank`, `6 Scrambled`, `4 Ponzo`, `4 Wireframe`, `4 Clay`, `8 PBR Hall`; `15` starting larger, `15` starting smaller to counter anchoring bias) + **`3` blank-grey catch trials** (`far_scale in {1.00, 1.35, 0.72}`). Participants adjust a comparison sphere until its perceived physical size matches the target sphere, yielding implied perceived distance ratio `R_human = s_final / far_scale` directly comparable to `R_GT = 1.9016 (+90.2%)` and metric model ratios.
- **Part 2 (3D Footprints and Craters / Exp 4, `28` trials, ~2 minutes, optional; total survey under 7 minutes):** `2` practice trials (`S39_snow_crater_L_bump` on `Cam B`, `S02_sand_footprint_R_dent` on `Cam A`, clearly marked not scored) + **`24` balanced main trials** + **`2` obvious oblique `el = 35 deg` deep-crater catch trials** (`S28_mud_crater_L_dent`, `S29_mud_crater_L_bump`). Why `24` main images: crossing `3` views (`Cam A` straight down, `Cam B` upright `rot = 0 deg`, `Cam B` turned `180 deg`) x `2` image light directions (`top`, `bottom`) x `2` relief polarities (`dent`, `bump`) produces `12` cells, and repeating every view x light x shape combination twice in the two most contrasting materials (`12 sand`, `12 snow`, balanced `12 footprint_L / 12 crater_M` and `12 dent / 12 bump`, forming `12` complete `(rot = 0, rot = 180)` matched pairs: `4` on `Cam A` and `8` on `Cam B`) measures every critical human contrast cleanly while keeping the entire study (Part 1 + Part 2) under 7 minutes. Humans are compared directly with all `18` Exp 4 footprint models evaluated on these exact `24` main images (`model_benchmarks_p2_24.json`).

### 3. Controls and Why Each Exists
- **Objective catch trials and pre-registered exclusion rules:** Part 1 excludes participants who fail `>= 2/3` blank-grey catch trials (`|ln(s_final / far_scale)| > ln(1.25)`); Part 2 excludes participants who fail both (`2/2`) obvious oblique deep-crater catch trials. This prevents inattentive or random clicking from polluting group means.
- **Balanced starting sizes (`15` above / `15` below) and exact `rot = 0/180` pairing:** Cancels motor-adjustment anchoring in Part 1 and guarantees exact within-participant `Flip180` measurement across `12` complete pairs (`4` on `Cam A` + `8` on `Cam B`) in Part 2.
- **Separated 18+ digital consent and ID-only trial storage:** Participant names and 18+ consent go to `v4-consent-registry` (`participant_id`, `participant_name`, `consented_18_plus`, `timestamp_utc` only), while trial submissions (`v4-part1-size`, `v4-part2-relief`) and automatic local `.json` backups contain only a random ID (`V4_XXXXXXXX`) with zero names or emails.

### 4. Models Compared
- **Part 1:** Directly compared against the `4` metric 3D models (`Depth Pro`, `MoGe-2`, `Metric3D v2`, `ZoeDepth`) on the exact `30` calibrated 6-stage ladder stimuli.
- **Part 2:** Directly compared against all `18` Exp 4 footprint models (`11` single-image depth + `4` normal + `3` RotFT) on the exact `24` main trial images (`model_benchmarks_p2_24.json`).

### 5. Readout and Statistical Plan
Part 1 aggregates per-participant geometric mean `R_human = s_final / far_scale` per stage and computes `95%` bootstrap CIs over participants (`N >= 20`). Part 2 computes per-participant top-lit vs bottom-lit accuracy per view (`Cam A`, `Cam B upright`, `Cam B turned 180 deg`) and `Flip180` on `Cam A` (`4` pairs) vs `Cam B` (`8` pairs), testing whether humans show the same oblique rescue observed in models (`Cam A` vs `Cam B`).

### 6. Alternatives Considered and Rejected
- **Storing participant names inside trial-response rows:** Rejected on privacy grounds; separating the consent registry from pseudonymous participant IDs guarantees raw trial data can be analyzed and archived safely without exposing personal names.
- **Using uncalibrated generative images for the human study:** Rejected because generative images lack exact ground-truth sphere distances (`R_GT = 1.902`) and exact 3D dent/bump meshes, preventing quantitative comparison against physical truth.

### 7. Limits
Data collection is ongoing (`N = 0` valid exports on disk; target `N >= 20`), so no human numbers are reported yet. Online browser studies cannot control exact monitor viewing distance or room ambient light across participants, which is why Part 1 relies on relative within-image size matching and Part 2 relies on within-participant `0 vs 180 deg` paired flips.

---
