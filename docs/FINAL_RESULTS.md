# FINAL RESULTS: Single Source of Truth (`CV8508`)

**Date:** 2026-12-02  
**Rule:** Every public deliverable (Website, 5 Companion PDFs, Overleaf Report, `DESIGN_DECISIONS.md`, Presentation Deck Package, and Clean Code Repository) copies claims and numbers **strictly from this file**. If any number changes, update this file first and propagate everywhere else. All intervals are 95% percentile bootstrap confidence intervals (10,000 resamples over independent rooms or layouts).

---

## 1. Final Claims (Grouped by Hypothesis: H1 [Exp 1, Exp 2], H2 [Exp 3, Exp 4], H3 [Exp 5])

### H1: Cast-Shadow Depth Pull (Exp 1)
- **Claim:** All 11 tested depth models shift predicted object depth toward a floor cast shadow relative to a shadow-free room, and once pose-matched non-shadow room lighting is subtracted (`S1 - N2`), metric 3D models show the largest pure cast-shadow pull while relative models derive roughly half to three-quarters of their raw shadow slope from local floor-bounce and shading cues on the ball itself.
- **Key numbers (95% CIs, 12 Cycles PBR rooms x 10 lighting conditions, 11 models):**
  - **Pure cast-shadow pull `w_s(S1 - N2)`** (uniform GT floor scale): **Metric 3D** `Depth Pro +0.856 [+0.771, +0.941]`, `ZoeDepth +0.792 [+0.631, +0.958]`, `MoGe-2 +0.757 [+0.719, +0.794]`, `Metric3D v2 +0.539 [+0.446, +0.633]`; **Diffusion** `Marigold (3 seeds) +0.460 [+0.274, +0.627]`; **Relative** `DA-V2-Small +0.650 [+0.504, +0.773]`, `DA3-Large +0.471 [+0.176, +0.794]`, `DA-V2-Base +0.428 [+0.319, +0.525]`, `DA3-Mono-Large +0.422 [+0.285, +0.553]`, `DPT-Large +0.362 [+0.219, +0.491]`, `DA-V2-Large +0.240 [+0.166, +0.311]`.
  - **Lighting decomposition (`S1 = N2 + pull`):** Regressing ball depth in `N2` (cast shadow OFF, identical directional lighting) on `(s - h)` gives near-zero slopes for metric and diffusion models (`ZoeDepth +0.013 [-0.104, +0.102]`, `Metric3D v2 +0.056 [+0.006, +0.100]`, `Depth Pro +0.141 [+0.032, +0.234]`, `MoGe-2 +0.172 [+0.134, +0.220]`, `Marigold +0.183 [+0.110, +0.260]`) versus large positive slopes for all five `DA-V2`/`DA3` relative models (`+0.486` to `+0.760`, accounting for `43-75%` of their raw 1D `S1` slope, or `56-74%` in the 2-predictor native-space regression).
  - **Physical shadow-free room control (`N1`, 16-light octagonal perimeter lighting):** Across all 240 floating renders in 12 rooms, whole-floor `p99` darkening has `median = 0.52%`, `237/240 <= 2.0%`, `max = 2.28%` (Room 03 lowest float); at `alpha = 0.81`, `floor_p90` has `max = 0.87%` and `median = -0.46%`. `S1 - N1` agrees within 95% CIs on `w_s` for `10/11` models (`DA-V2-Large` is `+0.240` vs `N2` and `+0.475 [+0.342, +0.597]` vs `N1`).
  - **Multi-light attenuation (`S1 -> S2a/2L -> S2b/3L -> S2c/4L`):** Adding competing cast shadows attenuates pull for metric and diffusion models (`Depth Pro 0.856 -> 0.656`, `MoGe-2 0.757 -> 0.500`, `Metric3D v2 0.539 -> 0.347`, `ZoeDepth 0.792 -> 0.473`, `Marigold 0.460 -> 0.102`).
  - **Shadow softness (`S3`, hard / medium / soft directional radius):** Pull remains positive across all blur levels (`Depth Pro 0.850 / 0.819 / 0.853`, `MoGe-2 0.756 / 0.764 / 0.781`, `ZoeDepth 0.662 / 0.760 / 0.885`, `Metric3D v2 0.247 / 0.598 / 0.551`).
  - **Bright-patch polarity side check (`L` vs `N2`):** Metric models reject a bright patch on the floor (`Depth Pro +0.009`, `MoGe-2 -0.004`, `Metric3D v2 -0.025`), except `ZoeDepth` (`+0.465`), whereas relative and diffusion models still follow bright patches (`+0.074` to `+0.469`).
- **Supporting experiment:** Exp 1 (12 Cycles PBR rooms x 10 lighting conditions: `S1, S2a, S2b, S2c, S3_hard, S3_med, S3_soft, N1, N2, L`, 11 single-image depth models).
- **Limits:** In `S2c` (4 lights), the darkest shadow coincides with the nearest shadow to the ball on floating poses (`j=1..4`: `max |s_near - s_dark| = 0.000 m`; on resting poses `j=0`: `max = 0.227 m`), so `S2c` separates average-shadow tracking from darkest/nearest tracking on floating poses but does not separate darkest from nearest. Also, `N2` leaves slight glossy floor reflections in shiny rooms (`Oak`, `Terrazzo`), which is why the physically shadow-free `N1` baseline is reported alongside `N2`.

### H1: Calibrated Corridor Size Scaling and Contact-Shadow Grounding (Exp 2)
- **Claim:** In calibrated 3D Cycles corridors (`R_GT = 1.901`), floating spheres collapse toward equal predicted depth, while adding ray-traced contact shadows restores five of six tested models (`Depth Pro`, `MoGe-2`, `DA3-Large`, `Metric3D v2`, `DA3-Mono-Large`) to within `6.4%` (`+6.3%` at 1 decimal place) of true physical distance scaling and keeps `Blank` and `Scrambled` pasted controls near zero for `Depth Pro` and `MoGe-2`.
- **Key numbers (4 calibrated Cycles corridors, `z_near = 3.275 m` eroded [`3.282 m` uneroded], `z_far = 6.225 m` eroded [`6.239 m` uneroded], `R_GT = 1.901`; sphere centers `3.387 m / 6.441 m`, `R_GT = 1.902`; true 3D radii `0.1463 m / 0.2781 m`; retinal radii matched `34.42 px` vs `34.05 px`):**
  - **Corridors floating -> +contact shadow (`R_GT = 1.901`):**
    - `Depth Pro` (raw metric): `1.504 -> 1.941` (`+2.1%` vs GT)
    - `MoGe-2` (raw metric): `1.298 -> 1.855` (`-2.4%` vs GT)
    - `DA3-Large` (BG-aligned relative): `1.285 -> 1.822` (`-4.2%` vs GT)
    - `Metric3D v2` (raw metric, exact Blender `fx = 787.3 px`): `1.513 -> 1.808` (`-4.9%` vs GT)
    - `DA3-Mono-Large` (BG-aligned relative): `1.248 -> 2.022` (`+6.3%` vs GT)
    - `ZoeDepth` (raw metric): `1.129 -> 1.507` (`-20.7%` vs GT)
  - **6-Stage Control Ladder (exact `s = 1.0` composites, `R_GT = 1.902` / `+90.2%`, 4 metric models):**
    - `Depth Pro`: Blank `+0.7% / +1.3%`, Scrambled `+3.3% / +1.2%`, Ponzo `+3.7% / +28.5%`, Wireframe `+33.6% / +82.5%`, Clay `+17.2% / +93.3%`, PBR Hall `+6.4% -> +90.3%`.
    - `MoGe-2`: Blank `+2.5% / -1.1%`, Scrambled `-0.4% / +5.6%`, Ponzo `+1.9% / +22.8%`, Wireframe `+7.9% / +73.3%`, Clay `+7.4% / +86.7%`, PBR Hall `+0.7% -> +85.3%`.
    - `Metric3D v2`: Blank `-3.3% / +26.7%`, Scrambled `-2.0% / -0.1%`, Ponzo `+1.2% / +50.0%`, Wireframe `+35.6% / +74.7%`, Clay `+34.4% / +73.9%`, PBR Hall `+27.9% -> +79.8%`.
    - `ZoeDepth`: Blank `-11.1% / +0.9%`, Scrambled `-5.6% / -1.4%`, Ponzo `-7.2% / +14.3%`, Wireframe `+0.3% / +33.0%`, Clay `+11.9% / +42.7%`, PBR Hall `+8.2% -> +31.7%`.
- **Supporting experiment:** Exp 2 (4 calibrated Cycles corridors on 6 models + 30 calibrated 6-stage ladder stimuli on 4 metric models + Survey v4 Part 1).
- **Limits:** In native Cycles corridors, glossy floor reflections in Oak Gallery partially ground floating spheres (`Depth Pro R_noshadow = 1.888` vs `1.204` in matte Concrete Loft); the pasted-sprite 6-stage ladder removes floor reflections and isolates the pure contact-shadow jump (`+6.4% -> +90.3%` for `Depth Pro`, `+0.7% -> +85.3%` for `MoGe-2`). `Metric3D v2` reaches `+26.7%` on `Blank +shadow` (`+30.0 pp` above `Blank float -3.3%`, absent on `Scrambled +shadow` at `-0.1%`).

### H2: Light-from-Above Prior, Rotation Fine-Tuning, and 3D Surface Relief (Exp 3)
- **Claim:** Depth and surface-normal models lock their light-from-above shading prior to the top of the 2D image frame even after equal-budget rotation fine-tuning up to 335M parameters, while oblique viewing angles sharply suppress convex/concave footprint flips, with 75% of that rescue coming from local oblique surface geometry and 25% from horizon context.
- **Key numbers (95% CIs):**
  - **Zero-shot rotated SUN397 photo test (30 test photos: 15 indoor + 15 outdoor; 7 models + 16-px room-blur control):** Zero-shot `DA-V2-Small/Base/Large`, `DSINE`, and `MoGe-2 Normals` stay screen-locked (`pooled shift -5.1` to `+5.3 deg`; `0/30` to `5/30` photos `> 90 deg`; under `16-px` Gaussian room blur, gravity share remains `0.01-0.15`), and zero-shot `DA3` checkpoints show the same lock (`DA3-Large` `shift180 = -13.90 deg [-25.04, -2.87]`, `scene_share = 0.141`, per-photo median `|shift| = 18.17 deg`; `DA3-Mono-Large` `+2.41 deg [-12.21, +15.51]`, `scene_share = 0.271`, per-photo median `|shift| = 20.59 deg`).
  - **Equal-step rotation fine-tuning (SUN397: 6,141 train / 400 val / 30 test, `min L1 = 17.39/255`; 3 DA-V2 sizes x 3 seeds = 9 runs at matched `10,000` steps, batch `16`, LR `1e-5/1e-4`):** All `9/9` runs fail the `90 deg` crossover bar. Global `180 deg` error drops `-55%` to `-62%` (`Small 0.289 -> 0.130`, `Base 0.245 -> 0.110`, `Large 0.239 -> 0.091`; `upright r = 0.9955-0.9970`), while larger models shift local shading *less*: pooled circular `180 deg` shift **`-12.81 deg`** (Small, seeds `[-11.03, -15.51, -11.89]`), **`-8.68 deg`** (Base, `[-7.07, -18.51, -0.49]`), **`+0.74 deg`** (Large, `[+4.11, -5.56, +3.67]`); per-photo median `|shift|` **`29.84 deg / 22.50 deg / 18.35 deg`**; photos `> 90 deg`: `[1,0,0]`, `[2,3,1]`, `[0,0,0]` of 30.
  - **Exp 3, footprints and craters (40 Cycles 3D reliefs across 4 materials [sand, plaster, mud, snow], 18 models, core `el=35 deg` + full sweep across 3 elevations `[20, 35, 50 deg]` x 24 azimuths x 4 rotations):**
    - Overhead **Cam A (nadir, `el=35 deg`)**: `16/18` models lock preferred light overhead (`phi0 = -24.0 deg` to `+15.1 deg`, `R^2 = 0.79-0.99`) with near-zero `180 deg` rotation shift (`-7.0 deg` to `+11.2 deg`; rotation-fine-tuned models `+5.55 / +1.98 / +2.86 deg`). Strongest `180 deg` flips: `DA-V2-Large 80.0% [68.8, 90.0]%`, `DA3-Mono-Large 77.5% [65.0, 88.8]%`, `MoGe-2 Normals 68.8% [56.2, 80.0]%`, `DA-V2-Large (RotFT) 62.5% [48.8, 76.2]%`, `DA-V2-Base (RotFT) 60.0% [46.2, 73.8]%`, `DA-V2-Base 57.5% [43.8, 71.2]%`, `Marigold Normals 55.0% [44.6, 65.0]%`, `Lotus Normals 52.1% [40.0, 64.2]%`.
    - Oblique **Cam B (`el=35 deg`)**: flipping drops sharply for every strongly flipping model (`DA-V2-Large 21.2% [11.2, 32.5]%`, `DA3-Mono-Large 13.8% [6.2, 22.5]%`, `MoGe-2 Normals 18.2% [9.1, 27.3]%`, `Metric3D v2 18.8% [10.0, 28.7]%`, `DA-V2-Large (RotFT) 23.8% [13.8, 35.0]%`, `Lotus Normals 29.6% [20.4, 39.2]%`).
  - **Horizon-free cropped Cam B control (`256x256` relief-only crop, 18 models [3 seeds for diffusion models, 1 for deterministic], GT `80/80 = 100.0%`):** Across the 10 sphere-passing baseline models, mean `180 deg` flip rate drops from **Cam A `48.6%`** to **Cropped Cam B (no horizon/sky/walls) `33.6%`** (`-15.0 pp`, **75.0% of total rescue**) to **Full Cam B `28.6%`** (`-5.0 pp`, **25.0% of total rescue**).
  - **Convex-sphere and raw-sign sanity check:** `ZoeDepth` (`0.0%` sphere check) and `Depth Pro` (`47.9%`) have verified correct metric depth sign (`far > near`, bump nearer than surrounding ring on S05); low sphere scores reflect weak local bump convexity recovery rather than sign inversion.
- **Supporting experiment:** Exp 3 (SUN397 zero-shot + equal-step rotation fine-tuning + 40 Cycles footprints & craters across `Cam A`, `Cam B`, and `Cropped Cam B` + convex-sphere sanity check).
- **Limits:** Five models fail the 90% convex-sphere sanity check (`ZoeDepth 0.0%`, `Marigold Normals 20.1%`, `Marigold 38.9%`, `Depth Pro 47.9%`, `Lotus Normals 55.6%`) and are flagged explicitly rather than excluded silently. On Cam B, 10-14 frames out of 160 (snow/plaster across `rot=0` and `rot=180`) produce flat ReLU outputs for `DA-V2-S/B (RotFT)` (`0` for `DA-V2-L (RotFT)`; excluded as invalid frames, never scored as zero). The three rotation-fine-tuned checkpoints evaluated on footprints (`da2_{small,base,large}_rotft_fp16.pt`) were trained for `10,000 / 6,000 / 4,500` steps, whereas the dedicated SUN397 capacity-scaling study uses matched `10,000` steps across 3 seeds per scale.

### H2: Moving Light, Stationary Ball (Exp 4)
- **Claim:** Temporal attention in video depth models does not solve moving-light inference better than single-frame depth models: across all 14 models on pure moving cast shadows (`0/255` ball shading change), every model shows strictly positive false motion (`+8.0%` to `+79.1%`), and three single-frame metric models (`Metric3D v2 +10.9%`, `MoGe-2 +14.7%`, `Depth Pro +17.2%`, all with full real-motion gain `G = 1.06-1.10`) outperform both `VDA-Large (+20.6%, G = 0.833)` and `VDA-Small (+25.9%, G = 0.657)` while video `DepthCrafter (+8.0%)` achieves low false motion only alongside halved real-motion gain (`G = 0.488`).
- **Key numbers (95% CIs, 24 Cycles layouts, unmirrored + horizontally mirrored averaged per layout, 14 models):**
  - **Main result: Pure Moving Cast Shadows (`0/255` ball shading change, +3 reference poles):**
    - **Best full-gain (`G >= 1.0`) single-frame metric models:** `Metric3D v2 +10.9% [+4.3%, +17.6%]` (`G = 1.074`; bare floor `+21.0% [+11.4%, +29.6%]`), `MoGe-2 +14.7% [+8.6%, +20.8%]` (`G = 1.057`; bare `+41.2% [+34.4%, +47.4%]`), `Depth Pro +17.2% [+9.9%, +24.4%]` (`G = 1.096`; bare `+40.1% [+33.9%, +46.0%]`).
    - **Video models:** `DepthCrafter +8.0% [+5.2%, +10.8%]` (low real-motion gain `G = 0.488`; bare `+25.9% [+20.7%, +31.5%]`), `VDA-Large +20.6% [+15.9%, +25.1%]` (`G = 0.833`; bare `+47.8% [+42.5%, +53.4%]`; pole reduction `-27.2 pp`; extra video pole benefit vs `DA-V2-Large` `+6.3 pp`), `VDA-Small +25.9% [+12.6%, +36.4%]` (`G = 0.657`; bare `+32.9% [+22.5%, +41.7%]`).
    - **Other single-frame models:** `DA-V2-Base +19.4% [+7.9%, +29.3%]` (`G = 1.037`), `DA3-Mono-Large +23.0% [+13.2%, +31.9%]` (`G = 1.051`), `DA-V2-Large +28.6% [+23.7%, +33.6%]` (`G = 1.086`), `Marigold (3 seeds) +30.6% [+3.8%, +58.9%]` (`G = 0.905`; seeds `+30.0% / +35.7% / +26.2%`), `DPT-Large +38.8% [+9.9%, +70.1%]` (`G = 0.859`), `DA-V2-Small +50.3% [+36.9%, +62.2%]` (`G = 1.124`), `DA3-Large +65.1% [+50.8%, +83.3%]` (`G = 1.050`), `ZoeDepth +79.1% [+61.6%, +97.9%]` (`G = 1.105`).
  - **Side result: Orbiting Sun (ball shading also moves across all 14 models):** Near-zero pooled means (`Metric3D v2 -0.3% [-5.9%, +5.3%]`, `DA-V2-Large -1.1% [-7.9%, +4.9%]`, `Depth Pro -2.2% [-12.3%, +7.4%]`, `VDA-Large -3.5% [-12.2%, +4.4%]`) reflect cancellation across opposite-sign sweep directions (`VDA-Large +7.1% / -14.4%`, `Depth Pro -20.1% / +16.2%`), while `MoGe-2 (-20.2%)`, `DA-V2-Base (-22.9%)`, and `DA3-Mono-Large (-24.4%)` reverse sign under moving ball shading and `VDA-Small (+38.5%)`, `DepthCrafter (+19.3%)`, `DA3-Large (+33.6%)`, `DA-V2-Small (+39.3%)`, `DPT-Large (+57.3%)`, `Marigold (3s, +60.1%)`, and `ZoeDepth (+78.9%)` stay strongly positive. Static repeated-frame drift is `<= 0.0022` under global background alignment (`max 0.00214` orbiting sun, `0.00153` pure moving shadows).
- **Supporting experiment:** Exp 4 (24 Cycles layouts x 16 frames x unmirrored/mirrored, all 14 depth models on both pure moving shadows and orbiting sun).
- **Limits:** `DepthCrafter`'s low normalized false motion (`+8.0%`) in pure moving shadows must be read alongside its muted real-motion gain (`G = 0.488` vs `0.657-1.124` for all other models). In the orbiting-sun side check, moving shading on the ball creates opposing depth shifts across sweep directions that cancel in the pooled mean.

### H3: Shadow-vs.-Size Cue Combination Across 3D Worlds (Exp 5)
- **Claim:** Every tested depth model combines cast-shadow recession (`bA > 0`) against opposing size growth (`bB < 0`) in a clean 2x2 factorial design, and 12 of 14 models change their shadow weight significantly across 3D environments after Holm-Bonferroni correction, showing that cue weights are scene-dependent rather than governed by one universal 3D rule.
- **Key numbers (95% CIs, 52 layouts across 4 Cycles worlds: `E1 Kersten Room 20`, `E2 Open Lawn 12`, `E3 Open Wood Plank 12`, `E4 Granite Cobblestone 8`; 4x5 grid with `v in {0, 0.2, 0.5, 1.0}` and `lam in {-1, 0, +0.5, +1.0, +1.5}`; no-shadow `v=0` clips composited from exact ball masks onto the empty background plate with verified `0/255` floor and ball invariance):**
  - **All 14/14 models** show strictly positive shadow pull `bA` at the core cell `(v=1.0, lam=+1.0)`: `MoGe-2 +0.094 [+0.033, +0.158]`, `DA-V2-Base +0.193 [+0.151, +0.237]`, `Depth Pro +0.208 [+0.093, +0.332]`, `DA-V2-Large +0.247 [+0.207, +0.286]`, `VDA-Small +0.266 [+0.214, +0.322]`, `DA-V2-Small +0.267 [+0.197, +0.342]`, `Metric3D v2 +0.281 [+0.234, +0.332]`, `Marigold (3 seeds) +0.355 [+0.243, +0.472]`, `DA3-Mono-Large +0.422 [+0.358, +0.488]`, `VDA-Large +0.456 [+0.383, +0.531]`, `ZoeDepth +0.479 [+0.399, +0.563]`, `DPT-Large +0.513 [+0.377, +0.662]`, `DepthCrafter (3 seeds) +0.954 [+0.893, +1.016]`, `DA3-Large +1.020 [+0.727, +1.353]`.
  - **All 14/14 models** show strictly negative size opposition `bB` (`-0.100 [-0.135, -0.064]` for `MoGe-2` to `-0.371 [-0.423, -0.326]` for `DepthCrafter`).
  - **Positive interaction `bAB` (CI > 0 in 8/14 models):** `Depth Pro +0.234 [+0.126, +0.362]`, `DPT-Large +0.211 [+0.126, +0.319]`, `Marigold +0.110 [+0.021, +0.206]`, `DA3-Mono-Large +0.093 [+0.065, +0.122]`, `VDA-Large +0.058 [+0.032, +0.084]`, `MoGe-2 +0.051 [+0.006, +0.094]`, `DA-V2-Large +0.049 [+0.023, +0.074]`, `DA-V2-Base +0.036 [+0.002, +0.071]`.
  - **Formal H3 cross-world omnibus permutation test (Holm-Bonferroni across 14 models):** **`12/14` models survive on `bA`** (`p_holm <= 0.0186`; only `Depth Pro p_holm = 0.0960` [raw `0.0480`] and `VDA-Small p_holm = 0.0960` [raw `0.0541`] miss `0.05`); **`3/14` survive on `bB`** (`MoGe-2`, `VDA-Large`, `DepthCrafter`, all `p_holm = 0.0014`); **`1/14` survives on `bAB`** (`DepthCrafter`, `p_holm = 0.0014`).
  - **No-cue threshold-crossing bias diagnostic (calibrated neutral thresholds `theta_p` on the clean clips):** Because the ball rises vertically in the image along the perspective ground plane, pure height-in-the-image (`v=0, lam=0`, zero shadow, zero size change) already exceeds `theta_p` in `54.8%` of `DA-V2-Large`, `31.7%` of `VDA-Large`, `79.8%` of `MoGe-2`, `22.1%` of `ZoeDepth`, and `80.8%` of `Depth Pro` clips. Under opposing size growth (`lam=+1`), adding the shadow (`v=0 -> v=1`) raises recession crossings from `17.3% -> 99.0%` (`DA-V2-Large`), `7.7% -> 89.4%` (`VDA-Large`), `69.2% -> 78.8%` (`MoGe-2`), `14.4% -> 56.7%` (`ZoeDepth`), and `55.8% -> 77.9%` (`Depth Pro`).
- **Supporting experiment:** Exp 5 (clean 2x2 factorial inside the 4x5 grid, 52 layouts across 4 Cycles worlds, all 14 depth models).
- **Limits:** The grid uses shadows moving away only. Baseline `b0` is strongly positive (`+0.40` to `+0.87`) for `12/14` models because the ball rises vertically in the image along the perspective ground plane, which is cleanly subtracted in `bA = y(1,0) - y(0,0)` and `bB = y(0,1) - y(0,0)`. `DA3-Large` drops 2 degenerate calibration layouts (`G < 0.05`, `n=50`) and `DepthCrafter` drops 1 (`n=51`).

---

## 2. Complete 21-Checkpoint Model Roster & Experiment Subset Rationale

| # | Model Key | Display Name | Family | Exact Checkpoint ID | Raw Output Type & Units | Experiments Used In |
|---:|---|---|---|---|---|---|
| 1 | `da2_small` | DA-V2-Small | Relative | `depth-anything/Depth-Anything-V2-Small-hf` | `disparity` (a.u.) | Exp 1, 3 (photos + footprints), 4, 5 |
| 2 | `da2_base` | DA-V2-Base | Relative | `depth-anything/Depth-Anything-V2-Base-hf` | `disparity` (a.u.) | Exp 1, 3 (photos + footprints), 4, 5 |
| 3 | `da2_large` | DA-V2-Large | Relative | `depth-anything/Depth-Anything-V2-Large-hf` | `disparity` (a.u.) | Exp 1, 3 (photos + footprints), 4, 5 |
| 4 | `da3_large` | DA3-Large | Relative | `depth-anything/DA3-LARGE` | `depth` (affine a.u.) | Exp 1, 2 (corridors), 3 (photos + footprints), 4, 5 |
| 5 | `da3mono_large` | DA3-Mono-Large | Relative | `depth-anything/DA3MONO-LARGE` | `depth` (affine a.u.) | Exp 1, 2 (corridors), 3 (photos + footprints), 4, 5 |
| 6 | `dpt_large` | DPT-Large | Relative | `Intel/dpt-large` | `disparity` (a.u.) | Exp 1, 3 (footprints), 4, 5 |
| 7 | `depthpro` | Depth Pro | Metric 3D | `apple/DepthPro-hf` (fp32) | `metric_depth` (m) | Exp 1, 2 (corridors + ladder), 3 (footprints), 4, 5 |
| 8 | `moge2` | MoGe-2 | Metric 3D | `Ruicheng/moge-2-vitl` | `metric_depth` (m) | Exp 1, 2 (corridors + ladder), 3 (footprints), 4, 5 |
| 9 | `metric3d_vitl` | Metric3D v2 | Metric 3D | `JUGGHM/Metric3D/metric_depth_vit_large_800k.pth` (exact `fx`) | `metric_depth` (m) | Exp 1, 2 (corridors + ladder), 3 (footprints), 4, 5 |
| 10 | `zoedepth` | ZoeDepth | Metric 3D | `Intel/zoedepth-nyu-kitti` (fp32) | `metric_depth` (m) | Exp 1, 2 (corridors + ladder), 3 (footprints), 4, 5 |
| 11 | `marigold` | Marigold (ens=10) | Diffusion | `prs-eth/marigold-depth-v1-1` (fp16, 4 steps, 3 seeds) | `affine_depth` ([0,1]) | Exp 1, 3 (footprints), 4, 5 |
| 12 | `vda_small` | VDA-Small | Video (Relative) | `depth-anything/Video-Depth-Anything-Small` | `disparity` (video a.u.) | Exp 4, 5 |
| 13 | `vda_large` | VDA-Large | Video (Relative) | `depth-anything/Video-Depth-Anything-Large` | `disparity` (video a.u.) | Exp 4, 5 |
| 14 | `depthcrafter` | DepthCrafter | Video (Diffusion) | `tencent/DepthCrafter` + `svd-xt` (fp16, 3 seeds) | `disparity` (video a.u.) | Exp 4, 5 |
| 15 | `dsine` | DSINE | Normal | `hugoycj/DSINE-hub:DSINE` | `normal` (XYZ) | Exp 3 (photos + footprints) |
| 16 | `moge2_normal` | MoGe-2 Normals | Normal | `Ruicheng/moge-2-vitl-normal` | `normal` (XYZ) | Exp 3 (photos + footprints) |
| 17 | `marigold_normals` | Marigold Normals | Diffusion Normal | `prs-eth/marigold-normals-v1-1` (fp16, 3 seeds) | `normal` (XYZ) | Exp 3 (footprints) |
| 18 | `lotus_normals` | Lotus Normals | Diffusion Normal | `jingheya/lotus-normal-g-v1-1` (fp16, 3 seeds) | `normal` (XYZ) | Exp 3 (footprints) |
| 19 | `da2_small_rotft` | DA-V2-S (RotFT) | Fine-Tuned | `depth-anything/Depth-Anything-V2-Small-hf` + rotation fine-tune (`10k x 3` SUN397; `10k` footprints) | `disparity` (a.u.) | Exp 3 (photos + footprints) |
| 20 | `da2_base_rotft` | DA-V2-B (RotFT) | Fine-Tuned | `depth-anything/Depth-Anything-V2-Base-hf` + rotation fine-tune (`10k x 3` SUN397; `6k` footprints) | `disparity` (a.u.) | Exp 3 (photos + footprints) |
| 21 | `da2_large_rotft` | DA-V2-L (RotFT) | Fine-Tuned | `depth-anything/Depth-Anything-V2-Large-hf` + rotation fine-tune (`10k x 3` SUN397; `4.5k` footprints) | `disparity` (a.u.) | Exp 3 (photos + footprints) |

**Why each experiment uses its specific model subset:**
- **Exp 1 (11 single-image depth models):** Static single images require single-frame depth maps; video models require multi-frame clips, and surface-normal models do not output floor-to-ball distance.
- **Exp 2 (4 metric models + 2 aligned DA3 comparators in corridors; 4 metric models on the 6-stage ladder):** Physical Emmert distance ratio `R = z_far / z_near` is directly well-defined in metres for metric depth models (`Depth Pro`, `MoGe-2`, `Metric3D v2`, `ZoeDepth`), with `DA3-Large` and `DA3-Mono-Large` included in corridors via background affine alignment to GT corridor depth.
- **Exp 3, SUN397 photo test and equal-step fine-tuning (7 zero-shot baselines + 3 DA-V2 scales x 3 seeds = 9 runs):** Full-weight rotation self-distillation isolates model-capacity scaling (`24.8M`, `97.5M`, `335.3M`) within one clean architecture family at matched step, batch, and learning-rate budgets, alongside zero-shot relative and surface-normal comparators (`DA-V2-S/B/L`, `DA3-Large`, `DA3-Mono-Large`, `DSINE`, `MoGe-2 Normals`).
- **Exp 3, footprints and craters (18 models: 11 single-image depth + 4 normal + 3 RotFT):** Static 3D relief convexity/concavity can be read directly from both depth maps (via projective plane detrending) and surface normals (via ring-subtracted radial tilt), and includes the 3 rotation-fine-tuned checkpoints to test whether SUN397 rotation training transfers to 3D reliefs. Video models are omitted because stimuli are static single frames.
- **Exp 4 and Exp 5 (all 14 depth models: 11 single-image + 3 video):** 16-frame video clips allow direct apples-to-apples comparison between video models (`VDA-Small`, `VDA-Large`, `DepthCrafter`) and frame-by-frame single-image models across all three depth families; surface-normal models do not predict 3D translation in depth.
---

## 3. Human Study Status (`Survey v4`, `cycles-size-task-v4`)

- **Live URL:** `https://incandescent-hotteok-387c0c.netlify.app`
- **Status:** **Data collection under way** (pre-registered target `N >= 20`).
- **Protocol Summary:**
  - **Consent & Privacy Separation:** 18+ digital consent stored in `v4-consent-registry` (`participant_id`, `participant_name`, `consented_18_plus`, `timestamp_utc` only). Trial responses (`v4-part1-size`, `v4-part2-relief`) and auto-downloaded `.json` backups contain random `participant_id` (`V4_XXXXXXXX`) only (zero names or emails).
  - **Part 1 (Size Matching / Exp 2, 35 trials):** 2 practice + 30 calibrated Cycles main trials (`4 blank`, `6 scrambled`, `4 ponzo`, `4 wire`, `4 clay`, `8 pbr`; 15 starting above, 15 starting below) + 3 obvious blank-grey catch trials (`far_scale in {1.00, 1.35, 0.72}`; exclude if `>= 2` fail `|ln(s_final / far_scale)| > ln(1.25)`). Implied perceived ratio `R_human = s_final / far_scale` vs physical truth `R_GT = 1.9016 (+90.2%)`.
  - **Part 2 (3D Footprints & Craters / Exp 3, 28 trials, ~2 minutes, optional; total study under 7 minutes):** 2 practice (`S39_snow_crater_L_bump` on `Cam B`, `S02_sand_footprint_R_dent` on `Cam A`, clearly marked not scored) + 24 balanced main trials covering all `12` cells (`3 views [Cam A straight down, Cam B upright, Cam B turned 180 deg] x 2 image lights [top, bottom] x 2 answers [dent, bump]`), each appearing twice (`1 sand`, `1 snow`), with `12 footprint_L / 12 crater_M`, `12 dent / 12 bump`, and `12` complete `(rot=0, rot=180)` matched pairs (`4` on `Cam A` + `8` on `Cam B`) + 2 obvious oblique `el=35 deg` deep-crater catch trials (`S28_mud_crater_L_dent`, `S29_mud_crater_L_bump`; exclude if both fail). Humans are compared directly with all 18 Exp 3 footprint models on these exact 24 main images (`model_benchmarks_p2_24.json`).

---

## 4. Complete Verified Master Reference Tables

### Table 4.1: Exp 1 Cast-Shadow Pull & Lighting Decomposition (11 Models, 12 Cycles Rooms)

| Model | Family | `S1` Pull vs `N2` [95% CI] | `S1` Pull vs `N1` [95% CI] | Raw Metric `S1` | 1D `N2` Slope [95% CI] | 2-Pred `N2` Slope [95% CI] | `S2a` (2L) | `S2b` (3L) | `S2c` (4L) | `L` (Bright) | `S3` (H/M/S) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Depth Pro | Metric | **+0.856** [+0.771, +0.941] | +0.860 [+0.734, +0.976] | +0.564 | +0.141 [+0.032, +0.234] | +0.097 [-0.010, +0.188] | +0.738 | +0.744 | +0.656 | +0.009 | .850/.819/.853 |
| ZoeDepth | Metric | **+0.792** [+0.631, +0.958] | +0.709 [+0.580, +0.824] | +0.239 | +0.013 [-0.104, +0.102] | +0.041 [-0.089, +0.138] | +0.689 | +0.675 | +0.473 | +0.465 | .662/.760/.885 |
| MoGe-2 | Metric | **+0.757** [+0.719, +0.794] | +0.799 [+0.748, +0.849] | +0.982 | +0.172 [+0.134, +0.220] | +0.165 [+0.121, +0.216] | +0.657 | +0.613 | +0.500 | -0.004 | .756/.764/.781 |
| DA-V2-Small | Relative | **+0.650** [+0.504, +0.773] | +0.758 [+0.706, +0.809] | +0.650 | +0.486 [+0.352, +0.639] | +0.339 [+0.194, +0.505] | +0.576 | +0.599 | +0.503 | +0.376 | .548/.593/.521 |
| Metric3D v2 | Metric | **+0.539** [+0.446, +0.633] | +0.519 [+0.440, +0.597] | +0.385 | +0.056 [+0.006, +0.100] | +0.019 [-0.032, +0.062] | +0.466 | +0.477 | +0.347 | -0.025 | .247/.598/.551 |
| DA3-Large | Relative | **+0.471** [+0.176, +0.794] | +0.816 [+0.547, +1.069] | +0.471 | +0.611 [+0.212, +1.003] | +0.600 [+0.226, +0.994] | +0.232 | +0.331 | +0.193 | +0.232 | .425/.356/.355 |
| Marigold (3s) | Diffusion | **+0.460** [+0.274, +0.627] | +0.529 [+0.318, +0.707] | +0.460 | +0.183 [+0.110, +0.260] | +0.062 [-0.001, +0.131] | +0.286 | +0.336 | +0.102 | +0.304 | .540/.522/.440 |
| DA-V2-Base | Relative | **+0.428** [+0.319, +0.525] | +0.414 [+0.297, +0.538] | +0.428 | +0.584 [+0.485, +0.689] | +0.456 [+0.346, +0.574] | +0.409 | +0.409 | +0.372 | +0.237 | .347/.399/.403 |
| DA3-Mono-Large | Relative | **+0.422** [+0.285, +0.553] | +0.147 [-0.073, +0.370] | +0.422 | +0.760 [+0.599, +0.930] | +0.677 [+0.504, +0.855] | +0.484 | +0.491 | +0.451 | +0.074 | .337/.393/.427 |
| DPT-Large | Relative | **+0.362** [+0.219, +0.491] | +0.435 [+0.244, +0.609] | +0.362 | +0.254 [+0.158, +0.346] | +0.084 [+0.012, +0.166] | +0.360 | +0.388 | +0.335 | +0.469 | .339/.480/.485 |
| DA-V2-Large | Relative | **+0.240** [+0.166, +0.311] | +0.475 [+0.342, +0.597] | +0.240 | +0.716 [+0.634, +0.800] | +0.663 [+0.583, +0.748] | +0.300 | +0.324 | +0.323 | +0.146 | .217/.261/.324 |

### Table 4.2: Exp 2 Calibrated Corridors (`R_GT = 1.901`) & 6-Stage Control Ladder (`R_GT = 1.902` / `+90.2%`)

| Model | Corridor Float `R` | Corridor Contact Shadow `R` (vs GT) | Blank (Float / Shadow) | Scrambled (Float / Shadow) | Ponzo (Float / Shadow) | Wireframe (Float / Shadow) | Clay (Float / Shadow) | PBR Hall (Float / Shadow) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Depth Pro | 1.504 | **1.941** (+2.1%) | +0.7% / +1.3% | +3.3% / +1.2% | +3.7% / +28.5% | +33.6% / +82.5% | +17.2% / +93.3% | +6.4% / **+90.3%** |
| MoGe-2 | 1.298 | **1.855** (-2.4%) | +2.5% / -1.1% | -0.4% / +5.6% | +1.9% / +22.8% | +7.9% / +73.3% | +7.4% / +86.7% | +0.7% / **+85.3%** |
| Metric3D v2 | 1.513 | **1.808** (-4.9%) | -3.3% / +26.7% | -2.0% / -0.1% | +1.2% / +50.0% | +35.6% / +74.7% | +34.4% / +73.9% | +27.9% / **+79.8%** |
| ZoeDepth | 1.129 | **1.507** (-20.7%) | -11.1% / +0.9% | -5.6% / -1.4% | -7.2% / +14.3% | +0.3% / +33.0% | +11.9% / +42.7% | +8.2% / **+31.7%** |
| DA3-Large (BG-aligned rel) | 1.285 | **1.822** (-4.2%) | -- | -- | -- | -- | -- | -- |
| DA3-Mono-Large (BG-aligned rel) | 1.248 | **2.022** (+6.3%) | -- | -- | -- | -- | -- | -- |
| **Humans (Survey v4)** | -- | -- | **Data collection under way (target `N >= 20`)** | -- | -- | -- | -- | -- |

### Table 4.3: Exp 3a SUN397 Photo Test & Equal-Step Rotation Fine-Tuning (10k Steps x 3 Seeds + Zero-Shot DA3)

| Model | Protocol | Params | Global `180 deg` Error | Upright `r` | Pooled `180 deg` Shift | Per-Photo Median `|Shift|` | Photos `> 90 deg` | Scene Share | Bar (`>= 90 deg`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| DA-V2-Small | 10k, bs=16, 3 seeds | 24.8M | 0.289 -> 0.130 | 0.9955 | **-12.81 deg** (`[-11.03, -15.51, -11.89]`, spread 4.49) | **29.84 deg** | `[1,0,0]/30` | 0.319 | **3/3 FAIL** |
| DA-V2-Base | 10k, bs=16, 3 seeds | 97.5M | 0.245 -> 0.110 | 0.9961 | **-8.68 deg** (`[-7.07, -18.51, -0.49]`, spread 18.02) | **22.50 deg** | `[2,3,1]/30` | 0.269 | **3/3 FAIL** |
| DA-V2-Large | 10k, bs=16, 3 seeds | 335.3M | 0.239 -> 0.091 | 0.9970 | **+0.74 deg** (`[+4.11, -5.56, +3.67]`, spread 9.66) | **18.35 deg** | `[0,0,0]/30` | 0.269 | **3/3 FAIL** |
| DA3-Large | Zero-shot | 410.9M* | -- | 1.000 | **-13.90 deg** `[-25.04, -2.87]` | 18.17 deg | -- | 0.141 | Screen-locked |
| DA3-Mono-Large | Zero-shot | 334.2M* | -- | 1.000 | **+2.41 deg** `[-12.21, +15.51]` | 20.59 deg | -- | 0.271 | Screen-locked |

*\*Exact cached `model.safetensors` parameter counts (`DA3-Large`: 410.9M total = 351.6M depth backbone+head + 59.3M camera encoder/decoder; `DA3-Mono-Large`: 334.2M total).*

### Table 4.4: Exp 3b Footprints and Craters + Horizon-Free Cropped Control + Full Sweep (All 18 Models)

| Model | Family | Sphere Check | Cam A Top / Bot Acc | Cam A Flip180 [95% CI] | Cropped Cam B Flip180 [95% CI] | Full Cam B Flip180 [95% CI] | Cam A `el35` `phi0` (`R^2`) | Cam A `sh180` | Survey v4 Part 2 24-Trial Flip (A / B) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| DA-V2-Large | Relative | 100.0% | 95.0 / 15.0% | **80.0%** [68.8, 90.0] | **40.0%** [26.2, 55.0] | **21.2%** [11.2, 32.5] | -7.6 deg (0.97) | +4.5 deg | 75.0% / 14.3% |
| DA3-Mono-Large | Relative | 100.0% | 91.2 / 16.2% | **77.5%** [65.0, 88.8] | **26.2%** [16.2, 37.5] | **13.8%** [6.2, 22.5] | +5.1 deg (0.97) | -5.7 deg | 50.0% / 0.0% |
| MoGe-2 Normals | Normal | 100.0% | 87.5 / 18.8% | **68.8%** [56.2, 80.0] | **27.5%** [15.0, 40.0] | **18.2%** [9.1, 27.3] | +5.1 deg (0.98) | -4.0 deg | 50.0% / 0.0% |
| DA-V2-L (RotFT) | Fine-Tuned | 100.0% | 83.8 / 23.8% | **62.5%** [48.8, 76.2] | **12.5%** [5.0, 21.2] | **23.8%** [13.8, 35.0] | -5.1 deg (0.97) | +2.9 deg | 50.0% / 25.0% |
| DA-V2-B (RotFT) | Fine-Tuned | 100.0% | 83.8 / 26.2% | **60.0%** [46.2, 73.8] | **22.5%** [12.5, 33.8] | **37.5%** [25.0, 50.0] | +6.7 deg (0.91) | +2.0 deg | 50.0% / 42.9% |
| DA-V2-Base | Relative | 100.0% | 81.2 / 26.2% | **57.5%** [43.8, 71.2] | **35.0%** [23.8, 46.2] | **37.5%** [26.2, 48.8] | +15.1 deg (0.93) | -5.1 deg | 50.0% / 42.9% |
| Marigold Normals (3s) | Diff Norm | 20.1% (F) | 70.8 / 34.2% | **55.0%** [44.6, 65.0] | **46.2%** [36.7, 55.4] | **48.3%** [40.4, 56.2] | -2.2 deg (0.95) | -7.0 deg | 66.7% / 58.3% |
| Lotus Normals (3s) | Diff Norm | 55.6% (F) | 77.9 / 30.8% | **52.1%** [40.0, 64.2] | **40.8%** [31.7, 49.6] | **29.6%** [20.4, 39.2] | +11.9 deg (0.79) | -2.5 deg | 50.0% / 45.8% |
| MoGe-2 | Metric | 100.0% | 72.4 / 35.9% | **44.6%** [31.1, 58.1] | **40.0%** [27.5, 52.5] | **32.0%** [20.5, 44.9] | +5.4 deg (0.87) | -7.0 deg | 50.0% / 33.3% |
| Depth Pro | Metric | 47.9% (F) | 68.8 / 32.5% | **43.8%** [31.2, 56.2] | **31.2%** [22.5, 40.0] | **25.0%** [16.2, 35.0] | +8.5 deg (0.95) | +5.9 deg | 50.0% / 37.5% |
| Metric3D v2 | Metric | 100.0% | 65.0 / 37.5% | **35.0%** [21.2, 48.8] | **27.5%** [16.2, 38.8] | **18.8%** [10.0, 28.7] | -7.0 deg (0.96) | +2.6 deg | 25.0% / 25.0% |
| DSINE | Normal | 100.0% | 47.5 / 46.2% | **33.8%** [21.2, 47.5] | **42.5%** [32.5, 52.5] | **36.2%** [25.0, 47.5] | -2.3 deg (0.68) | gated | 50.0% / 37.5% |
| DPT-Large | Relative | 91.7% | 53.8 / 41.2% | **32.5%** [20.0, 46.2] | **32.5%** [22.5, 42.5] | **38.8%** [28.7, 48.8] | +5.9 deg (0.84) | +11.2 deg | 0.0% / 62.5% |
| DA-V2-S (RotFT) | Fine-Tuned | 100.0% | 71.2 / 38.8% | **32.5%** [20.0, 46.2] | **36.2%** [23.8, 48.8] | **42.1%** [30.3, 53.9] | -14.4 deg (0.97) | +5.6 deg | 75.0% / 50.0% |
| Marigold (3s) | Diffusion | 38.9% (F) | 66.7 / 42.1% | **32.1%** [21.7, 43.3] | **10.0%** [3.8, 17.5] | **8.8%** [3.3, 15.0] | -24.0 deg (0.89) | -0.6 deg | 8.3% / 0.0% |
| ZoeDepth | Metric | 0.0% (F) | 68.8 / 38.8% | **30.0%** [18.8, 42.5] | **7.5%** [2.5, 13.8] | **62.5%** [52.5, 72.5] | +0.8 deg (0.99) | -4.6 deg | 0.0% / 62.5% |
| DA-V2-Small | Relative | 100.0% | 63.7 / 35.0% | **28.7%** [16.2, 42.5] | **38.8%** [26.2, 51.2] | **42.5%** [30.0, 56.2] | -4.5 deg (0.95) | +4.3 deg | 25.0% / 71.4% |
| DA3-Large | Relative | 95.8% | 51.2 / 43.8% | **27.5%** [17.5, 37.5] | **26.2%** [17.5, 35.0] | **27.5%** [17.5, 37.5] | -96.4 deg (0.26) | gated | 25.0% / 25.0% |
| **10-Model Mean** *(sphere-pass baseline)* | -- | >=90% | -- | **48.6%** | **33.6%** (**75.0%** rescue) | **28.6%** (**+25.0%** horizon) | -- | -- | -- |

### Table 4.5: Exp 4 Moving Light (Pure Moving Cast Shadows Primary + Orbiting Sun Side Check; All 14 Models, 24 Cycles Layouts)

| Model | Family / Type | Pure Shadow Gain `G` | Pure Shadow `A_ref / G` (+3 Poles) [95% CI] | Pure Shadow `A_noref / G` (Bare) [95% CI] | Orbiting Sun `A_ref / G` (+3 Poles) [95% CI] |
|---|---|---:|---:|---:|---:|
| DepthCrafter | Video Diffusion | 0.488* | **+8.0%** [+5.2%, +10.8%] | +25.9% [+20.7%, +31.5%] | +19.3% [+14.6%, +24.7%] |
| **Metric3D v2** | Metric (single-frame) | 1.074 | **+10.9%** [+4.3%, +17.6%] | +21.0% [+11.4%, +29.6%] | -0.3% [-5.9%, +5.3%] |
| **MoGe-2** | Metric (single-frame) | 1.057 | **+14.7%** [+8.6%, +20.8%] | +41.2% [+34.4%, +47.4%] | -20.2% [-26.7%, -13.6%] |
| **Depth Pro** | Metric (single-frame) | 1.096 | **+17.2%** [+9.9%, +24.4%] | +40.1% [+33.9%, +46.0%] | -2.2% [-12.3%, +7.4%] |
| DA-V2-Base | Relative (single-frame) | 1.037 | **+19.4%** [+7.9%, +29.3%] | +42.7% [+32.5%, +52.2%] | -22.9% [-45.5%, -4.5%] |
| VDA-Large | Video Relative | 0.833 | **+20.6%** [+15.9%, +25.1%] | +47.8% [+42.5%, +53.4%] | -3.5% [-12.2%, +4.4%] |
| DA3-Mono-Large | Relative (single-frame) | 1.051 | **+23.0%** [+13.2%, +31.9%] | +59.4% [+49.8%, +68.9%] | -24.4% [-38.6%, -11.5%] |
| VDA-Small | Video Relative | 0.657 | **+25.9%** [+12.6%, +36.4%] | +32.9% [+22.5%, +41.7%] | +38.5% [+28.2%, +50.2%] |
| DA-V2-Large | Relative (single-frame) | 1.086 | **+28.6%** [+23.7%, +33.6%] | +49.5% [+44.0%, +54.8%] | -1.1% [-7.9%, +4.9%] |
| Marigold (3 seeds) | Diffusion (single-frame) | 0.905 | **+30.6%** [+3.8%, +58.9%] | +24.0% [-12.8%, +61.2%] | +60.1% [+41.4%, +84.0%] |
| DPT-Large | Relative (single-frame) | 0.859 | **+38.8%** [+9.9%, +70.1%] | +36.5% [+16.5%, +61.1%] | +57.3% [+6.6%, +100.2%] |
| DA-V2-Small | Relative (single-frame) | 1.124 | **+50.3%** [+36.9%, +62.2%] | +72.4% [+62.0%, +83.0%] | +39.3% [+18.6%, +56.2%] |
| DA3-Large | Relative (single-frame) | 1.050 | **+65.1%** [+50.8%, +83.3%] | +76.6% [+64.4%, +92.2%] | +33.6% [+12.1%, +55.8%] |
| ZoeDepth | Metric (single-frame) | 1.105 | **+79.1%** [+61.6%, +97.9%] | +69.8% [+48.8%, +92.0%] | +78.9% [+53.3%, +110.4%] |

*\*DepthCrafter has low real-motion sensitivity (`G = 0.488` pure shadow, `0.486` orbiting sun, vs `0.657-1.124` for all other models). Orbiting-sun bare-floor `A_noref / G` for the single-frame comparators: Metric3D v2 `+6.8%`, MoGe-2 `-13.5%`, DA-V2-Base `-6.4%`, DA3-Mono-Large `-3.8%`, DA3-Large `+47.0%`, DA-V2-Small `+65.2%`, Marigold `+69.6%`, ZoeDepth `+81.3%`, DPT-Large `+93.9%`.*

### Table 4.6: Exp 5 Clean 2x2 Factorial Inside the 4x5 Grid (14 Models, 52 Layouts Across 4 Worlds)

| Model | Family | `n` | `b0` (No-Cue Base) | `bA` (Shadow) [95% CI] | `bB` (Size) [95% CI] | `bAB` (Interact) [95% CI] | Holm `p(bA)` | Holm `p(bB)` | Holm `p(bAB)` | `bA` by World (`E1 / E2 / E3 / E4`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| DA-V2-Small | Relative | 52 | +0.614 | **+0.267** [+0.197, +0.342] | -0.136 [-0.193, -0.081] | +0.024 [-0.030, +0.081] | **0.0186 (Y)** | 0.8103 | 1.0000 | +0.30 / +0.17 / +0.44 / +0.06 |
| DA-V2-Base | Relative | 52 | +0.679 | **+0.193** [+0.151, +0.237] | -0.172 [-0.209, -0.137] | +0.036 [+0.002, +0.071] | **0.0060 (Y)** | 0.6614 | 1.0000 | +0.28 / +0.21 / +0.11 / +0.07 |
| DA-V2-Large | Relative | 52 | +0.623 | **+0.247** [+0.207, +0.286] | -0.186 [-0.212, -0.161] | +0.049 [+0.023, +0.074] | **0.0042 (Y)** | 0.6614 | 1.0000 | +0.28 / +0.19 / +0.34 / +0.10 |
| DA3-Large | Relative | 50 | +0.005 | **+1.020** [+0.727, +1.353] | -0.263 [-0.417, -0.118] | +0.118 [-0.043, +0.284] | **0.0088 (Y)** | 0.0760 | 0.3927 | +0.76 / +1.44 / +0.37 / +1.99 |
| DA3-Mono-Large | Relative | 52 | +0.466 | **+0.422** [+0.358, +0.488] | -0.214 [-0.243, -0.186] | +0.093 [+0.065, +0.122] | **0.0014 (Y)** | 0.5741 | 1.0000 | +0.45 / +0.21 / +0.71 / +0.24 |
| DPT-Large | Relative | 52 | +0.508 | **+0.513** [+0.377, +0.662] | -0.278 [-0.380, -0.197] | +0.211 [+0.126, +0.319] | **0.0014 (Y)** | 0.0616 | 1.0000 | +0.21 / +0.72 / +1.06 / +0.14 |
| Depth Pro | Metric | 52 | +0.756 | **+0.208** [+0.093, +0.332] | -0.325 [-0.407, -0.243] | +0.234 [+0.126, +0.362] | 0.0960 (n) | 0.3447 | 1.0000 | +0.12 / +0.15 / +0.51 / +0.06 |
| MoGe-2 | Metric | 52 | +0.874 | **+0.094** [+0.033, +0.158] | -0.100 [-0.135, -0.064] | +0.051 [+0.006, +0.094] | **0.0014 (Y)** | **0.0014 (Y)** | 0.1222 | +0.17 / -0.19 / +0.18 / +0.21 |
| Metric3D v2 | Metric | 52 | +0.634 | **+0.281** [+0.234, +0.332] | -0.147 [-0.168, -0.126] | -0.018 [-0.052, +0.017] | **0.0014 (Y)** | 0.3447 | 1.0000 | +0.14 / +0.27 / +0.37 / +0.52 |
| ZoeDepth | Metric | 52 | +0.446 | **+0.479** [+0.399, +0.563] | -0.149 [-0.201, -0.098] | +0.033 [-0.018, +0.086] | **0.0024 (Y)** | 0.8103 | 1.0000 | +0.51 / +0.59 / +0.59 / +0.07 |
| Marigold (3s) | Diffusion | 52 | +0.487 | **+0.355** [+0.243, +0.472] | -0.295 [-0.391, -0.208] | +0.110 [+0.021, +0.206] | **0.0080 (Y)** | 0.6614 | 1.0000 | +0.24 / +0.65 / +0.48 / +0.02 |
| VDA-Small | Video | 52 | +0.618 | **+0.266** [+0.214, +0.322] | -0.124 [-0.162, -0.085] | -0.010 [-0.047, +0.026] | 0.0960 (n) | 0.3447 | 1.0000 | +0.30 / +0.16 / +0.36 / +0.21 |
| VDA-Large | Video | 52 | +0.404 | **+0.456** [+0.383, +0.531] | -0.210 [-0.238, -0.182] | +0.058 [+0.032, +0.084] | **0.0014 (Y)** | **0.0014 (Y)** | 0.1222 | +0.51 / +0.18 / +0.74 / +0.31 |
| DepthCrafter (3s) | Video Diff | 51 | -0.353 | **+0.954** [+0.893, +1.016] | -0.371 [-0.423, -0.326] | +0.016 [-0.017, +0.053] | **0.0014 (Y)** | **0.0014 (Y)** | **0.0014 (Y)** | +0.96 / +0.76 / +1.28 / +0.78 |

**Exp 5 No-Cue Threshold-Crossing Bias Diagnostic (calibrated neutral threshold `theta_p` on clean clips):**

| Model | `theta_p` | No Shadow, Constant Size (`v=0, lam=0`) | Shadow, Constant Size (`v=1, lam=0`) | No Shadow, Growing Ball (`v=0, lam=+1`) | Shadow + Growing Ball (`v=1, lam=+1`) |
|---|---:|---:|---:|---:|---:|
| DA-V2-Large | 0.747 | 54.8% | 100.0% | 17.3% | 99.0% |
| VDA-Large | 0.733 | 31.7% | 100.0% | 7.7% | 89.4% |
| MoGe-2 | 0.833 | 79.8% | 79.8% | 69.2% | 78.8% |
| ZoeDepth | 0.715 | 22.1% | 61.5% | 14.4% | 56.7% |
| Depth Pro | 0.643 | 80.8% | 84.6% | 55.8% | 77.9% |
