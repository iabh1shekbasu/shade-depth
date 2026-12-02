# Pre-Registered Human Study Analysis Plan: Survey v4 (`cycles-size-task-v4`)

**Status:** Written and locked **before** collecting any v4 human data (`2026-12-01`).
**Live URL:** `https://incandescent-hotteok-387c0c.netlify.app`
**Form Separation:** All Survey v4 responses are stored in three separate Netlify Forms tables on the study site:
1. **`v4-consent-registry`:** `participant_id`, `participant_name`, `consented_18_plus`, `timestamp_utc` **ONLY** (no trial answers).
2. **`v4-part1-size`:** `participant_id` **ONLY** (zero name field), calibration metadata (`calibration_status: done|skipped`, `slider_moved`, `px_per_mm`), demographics (`device_type`, `normal_or_corrected_vision`, optional `age_range`), catch-trial flags, and all Part 1 trials.
3. **`v4-part2-relief`:** `participant_id` **ONLY** (zero name field), catch-trial flags, and all Part 2 trials (`response`, `correct`, `rt_ms`).

---

## 1. Part 1: Size Matching Task (Exp 5 / Emmert's Law & Cast-Shadow Anchor)

### 1.1 Exact Stimulus Design (2 Practice + 30 Main + 3 Catch Trials)
- **Practice:** 2 practice trials (`bg_blank.png`, floating and shadow sphere), clearly marked as practice and excluded from all scoring.
- **Main trials:** 30 calibrated Blender 4.3 Cycles trials (`768×768`) across the 6-stage illusion ladder:
  1. `blank` (4 trials: 2 floating, 2 +shadow)
  2. `scrambled` (6 trials: 4 floating, 2 +shadow)
  3. `ponzo` (4 trials: 2 floating, 2 +shadow)
  4. `wire` (4 trials: 2 floating, 2 +shadow)
  5. `clay` (4 trials: 2 floating, 2 +shadow)
  6. `pbr` (8 trials: 4 floating, 4 +shadow, across 4 calibrated 3D corridors)
- **Catch trials:** 3 obvious blank-grey equal-distance trials (`bg_blank.png`, floating sphere, no depth cues) with `far_scale ∈ {1.00, 1.35, 0.72}`, randomly interleaved with the 30 main trials.
- **Starting size balance:** Within the 30 main trials, **15 start above** the true pixel match (`s_start ∈ [1.20, 1.55] × far_scale`) and **15 start below** (`s_start ∈ [0.65, 0.83] × far_scale`); both `s_start` and `start_side ('above'|'below')` are logged on every trial.

### 1.2 Exact Formula Converting Participant Response to Perceived Size Ratio $R$
On every trial, the upper (far) sphere has fixed scale `far_scale` (`1.0` on all 30 main trials), and the participant resizes the lower (near) sphere to final scale `s_final` until the two spheres appear equal in size. Under Emmert's Law, apparent size scales as $S_{\text{app}} \propto \theta \cdot \hat{d}$, so apparent size equality ($s_{\text{final}} \cdot \hat{d}_{\text{near}} = \text{far\_scale} \cdot \hat{d}_{\text{far}}$) yields the participant's implied perceived distance / size ratio:

$$R_{\text{human}} = \text{PSE} = \frac{s_{\text{final}}}{\text{far\_scale}}$$

This is directly comparable to each depth model's predicted far-to-near depth ratio on the exact same rendered images:

$$R_{\text{model}} = \frac{\text{median}(Z_{\text{far}})}{\text{median}(Z_{\text{near}})}$$

In the calibrated Blender 4.3 Cycles corridors, the upper floor location sits at $z_{\text{far}} = 6.4409\text{ m}$ and the lower floor location sits at $z_{\text{near}} = 3.3872\text{ m}$, giving physical ground truth:

$$R_{\text{GT}} = \frac{z_{\text{far}}}{z_{\text{near}}} = 1.9016 \quad (+90.2\%)$$

- **Per-participant, per-stage ratio:** Geometric mean across all trials $t \in \mathcal{T}_c$ in stage/condition $c$:
  $$R_{p,c} = \exp\!\left(\frac{1}{|\mathcal{T}_c|} \sum_{t \in \mathcal{T}_c} \ln R_{\text{human}, p, t}\right)$$
- **Percentage of true physical Emmert effect ($+90.2\%$):**
  $$\%\text{Truth}_{p,c} = \frac{R_{p,c} - 1}{R_{\text{GT}} - 1} \times 100\% = \frac{R_{p,c} - 1}{0.9016} \times 100\%$$
  where $0\%$ corresponds to exact retinal pixel matching ($R = 1.0$) and $100\%$ corresponds to full physical 3D size constancy ($R = 1.9016$, i.e. $+90.2\%$).
- **Group summary & CIs:** Group geometric mean $\bar{R}_c = \exp(\text{mean}_p \ln R_{p,c})$ and mean $\%\text{Truth}_c$, with **10,000-resample percentile bootstrap 95% CIs over participants**.
- **Human-vs-Model table:** Every stage (both floating and +shadow) is reported alongside all four evaluated metric depth models (`Depth Pro`, `MoGe-2`, `Metric3D v2`, `ZoeDepth`) on the exact same 30 images (`exp5_corridors_and_ladder.json`).

### 1.3 Part 1 Exclusion & Sensitivity Rules
- A catch trial is failed if $|\ln(s_{\text{final}} / \text{far\_scale})| > \ln(1.25)$ (more than 25% away from exact pixel match on blank grey with zero depth cues).
- **Primary exclusion rule:** Exclude any participant who fails **2 or more** of the 3 catch trials (`n_catch_failed >= 2`). Always report `N_total`, `N_excluded_catch`, `N_excluded_incomplete`, and `N_included`.
- **Sensitivity checks (reported in appendix):** (a) calibrated (`calibration_status == 'done'`) vs default-skipped participants; (b) `start_side == 'above'` vs `'below'` anchor check; (c) normal/corrected vision `yes` vs `no`.

---

## 2. Part 2: Footprints & Craters Relief Task (Exp 4 / H2 Light-from-Above, 28 Trials, ~2 Minutes)

### 2.1 Exact Balanced Stimulus Design (2 Practice + 24 Main + 2 Catch = 28 Trials)
- **Practice:** 2 practice trials (`S39_snow_crater_L_bump` on `Cam B` and `S02_sand_footprint_R_dent` on `Cam A`, scenes outside the main set), clearly marked `PRACTICE (not scored)` and excluded from all scoring.
- **Main trials (24 images):** Strict balanced subset covering **3 views (`Cam A` straight down, `Cam B` upright `rot=0°`, `Cam B` turned `180°`) × 2 image light directions (`top`, `bottom`) × 2 correct answers (`dent`, `bump`) = 12 cells**, each appearing **twice: once in `sand` and once in `snow`** (the two most contrasting materials, keeping the entire survey under 7 minutes total):
  - Views: 8 `Cam A (Nadir)`, 8 `Cam B upright (rot=0°)`, 8 `Cam B turned 180° (rot=180°)`
  - Image light direction: 12 `top` / 12 `bottom` (4 / 4 within every view)
  - True polarity: 12 `dent` / 12 `bump` (4 / 4 within every view)
  - Shapes: 12 `footprint_L` / 12 `crater_M` (4 / 4 within every view)
  - Materials: 12 `sand` / 12 `snow` (4 / 4 within every view)
  - Exact rotation pairs: **12 complete `(rot=0°, rot=180°)` matched pairs** (4 exact pairs on `Cam A` + 8 exact pairs on `Cam B`), so every main trial has its exact 180° partner for within-participant flip computation.
- **Catch trials (2 trials):** The 2 most unmistakable oblique top-lit (`el=35°`, `Cam B`) deep `crater_L` trials (`S28_mud_crater_L_dent` and `S29_mud_crater_L_bump`), randomly interleaved among the 24 main trials.
- **Participant counter:** Displays `Trial X of 28` across all 28 trials (`PRACTICE (not scored) Trial 1 of 28` and `Trial 2 of 28`, followed by `Trial 3 of 28` through `Trial 28 of 28`).

### 2.2 Part 2 Outcomes, CIs, and Model Comparison
- **Per-cell accuracy (`% correct`):** Computed separately for every `(view × image light)` cell (`Cam A`, `Cam B upright`, `Cam B turned 180°` × `top`, `bottom`), plus pooled top-lit vs bottom-lit accuracy per camera.
- **180° Rotation Flip Rate:** For each participant $p$, computed over the **4 exact matched `(rot=0°, rot=180°)` pairs on `Cam A`** and **8 exact matched `(rot=0°, rot=180°)` pairs on `Cam B`**:
  $$\text{Flip}_{p,C} = \frac{1}{|P_C|} \sum_{k \in P_C} \mathbf{1}\!\left[\text{resp}_{p}(k, 0^\circ) \neq \text{resp}_{p}(k, 180^\circ)\right]$$
- **Response Time (RT):** Median RT (ms) per cell (diagnostic of top-lit vs bottom-lit ambiguity).
- **Group CIs:** **10,000-resample percentile bootstrap 95% CIs over participants** for every cell accuracy and flip rate.
- **Human-vs-Model comparison:** Reported directly alongside all 18 Exp 4 footprint models evaluated on the **exact same 24 main images** (`model_benchmarks_p2_24.json`), so human and model percentages are 100% stimulus-matched.

### 2.3 Part 2 Exclusion Rule
- **Primary exclusion rule:** Exclude any participant who fails **both** catch trials (`n_catch_failed >= 2` out of 2). Report `N_part2_total`, `N_part2_excluded_catch`, and `N_part2_included` explicitly.
- **Target sample size:** $N \ge 20$ valid participants (total study time ~6 to 7 minutes: ~4–5 min Part 1 + ~2 min optional Part 2).
