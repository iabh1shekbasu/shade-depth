# SHADE Human Study Analysis Plan

- **Plan date:** 2026-12-04 (locked prior to study deployment)
- **Study title:** Visual Perception Study: Size and Shape (MBZUAI)
- **Investigators:** Arina Kharlamova, Guoran Hu, Abhishek Basu (CV8508, MBZUAI)
- **Paired benchmark experiments:**
  - **Part 1** pairs with **Experiment 2 (Corridors)** (`results/exp2_corridors_final.json`).
  - **Part 2** pairs with **Experiment 3 (Light from above, footprints and craters)** (`results/exp3_light_from_above_final.json`).
- **Model comparison file:** `results/survey_v5_model_benchmarks.json` (copied read-only to `model_benchmarks_v5.json` / `model_benchmarks_v5.js` in the study site).
- **Prior pilot data handling:** Any pre-deployment pilot response is excluded from primary analyses and kept private and untouched.

---

## 1. Sample Size and Eligibility

- **Target sample size:** `N >= 20` complete, valid participants (completing both Part 1 and mandatory Part 2).
- **Eligibility:** Adults aged 18 or older with normal or corrected-to-normal vision, completing the study on a laptop, desktop, or tablet at roughly arm's length (~57 cm) in a quiet setting.
- **Privacy separation:** Participant names (optional, used only for thank-you and deduplication) are posted exclusively to the internal Netlify consent form (`consent-registry`), strictly separated from behavioral payloads (`part1-corridors`, `part2-footprints`), which carry only a crypto-random study ID (`P_XXXXXXXX`; analysis code accepts both `P_XXXXXXXX` and earlier `V5_XXXXXXXX` IDs). Raw responses are never committed or published.

### Analyzing Netlify exports

Save the two response exports as `part1-corridors.csv` and `part2-footprints.csv` in a private directory. Keep `consent-registry.csv` separate. The analyzer reads the JSON in each response row’s `payload` column and ignores the consent export. It also accepts the existing participant JSON bundles. Use only one copy of each response per analysis.

From the shade-depth repository, run `python survey/analyze_survey_v5.py --input-dir /path/to/exports`. Keep any output file outside the input directory.

---

## 2. Part 1 Design: Corridors Size-Matching Task (Pairs with Exp 2)

### 2.1 Stimuli and Conditions
- **Scenes:** The 4 path-traced 768 x 768 Cycles corridors from Experiment 2 (`01_oak_parquet_gallery`, `02_travertine_courtyard`, `04_polished_terrazzo_hall`, `05_industrial_concrete_loft`), where two matte spheres lie along the corridor floor at `z_near = 3.282 m` and `z_far = 6.239 m`, producing a calibrated true distance ratio of `R_GT = z_far / z_near = 1.901` (`1.9009`) when the two spheres have matched projected screen diameter (~68 px).
- **Two conditions:**
  1. **`shadow off`:** Same control as Experiment 1 `N2`: identical scene, geometry, camera, and lighting, with only the balls' cast shadows switched off (`visible_shadow = False`).
  2. **`shadow on`:** Full physical rendering with each ball casting its contact shadow onto the corridor floor.
- **Task:** Method of adjustment on the near (lower) sphere. Participants resize the lower sphere using the Smaller / Bigger / Confirm buttons, Up/Down arrow keys (Shift for fine steps), or mouse wheel under the default **objective (as objects in the scene)** instruction (recorded in metadata as `instr = "objective_scene"`): *"Resize the lower sphere until the two spheres look the same size, as objects in the scene."* An optional `?instr=objective` query parameter is also supported and recorded in metadata.
- **Screen calibration:** Standard credit/ID card width slider (85.6 mm) before Part 1 (optional skip defaults to `3.7734` CSS px/mm; calibration status is recorded).

### 2.2 Trial Structure and Counts (~5 to 6 minutes)
- **Total trials in Part 1:** **21 trials**
  - **2 practice trials** (not scored; clearly labelled `PRACTICE`): 1 `shadow off` corridor (`01_oak_parquet_gallery`, starting above) and 1 `shadow on` corridor (`05_industrial_concrete_loft`, starting below).
  - **16 main trials** (scored, randomized order): 4 corridors x 2 conditions (`shadow off`, `shadow on`) x 2 counterbalanced start-size directions (1 repetition starting above `[1.20, 1.55] x far_scale`, 1 repetition starting below `[0.65, 0.83] x far_scale`).
  - **3 catch trials** (scored for attention screening, interleaved randomly with main trials): neutral grey (`#7f7f7f`) canvas with no corridor depth cues, showing two identical spheres with `far_scale` in `{1.00, 1.35, 0.72}` and counterbalanced start sizes.
- **Mid-task break:** Short optional rest screen halfway through the scored trials.

### 2.3 Part 1 Exclusion Rule
- A catch trial fails if `|ln(s_final / far_scale)| > ln(1.25) = 0.223144` (more than 25% off the pixel match on the neutral grey canvas).
- A participant's Part 1 data is flagged and excluded from primary Part 1 group summaries if `>= 2 of 3` catch trials fail.

### 2.4 Part 1 Primary Outcomes (Mirroring Exp 2 Model Metrics)
For each main trial `k`, let `PSE_k = s_final_k / far_scale_k` (with `far_scale_k = 1.0`). Under Emmert's law, `PSE_k` estimates the implied far-to-near distance ratio `R`.
For each participant `i` and condition `c in {shadow_off, shadow_on}` (and optionally per corridor):
1. **Geometric mean implied distance ratio:**
   `R_{i,c} = exp(mean_k ln(PSE_{i,c,k}))`
2. **Brunswik constancy ratio (`% of truth`):**
   `B_{i,c} = (R_{i,c} - 1) / (R_GT - 1)` (also reported as `100 * B_{i,c}%`, where `0%` = flat screen match and `100%` = full 3D distance scaling at `R_GT = 1.901`).
3. **Thouless constancy ratio (logarithmic constancy, Thouless 1931; Elner & Wright 2014):**
   `T_{i,c} = ln(R_{i,c}) / ln(R_GT)` (`ln(R_{i,c}) / ln(1.901)`).
4. **Contact-shadow effect (paired within-participant difference):**
   `Delta_B_i = B_{i, shadow_on} - B_{i, shadow_off}` and `Delta_T_i = T_{i, shadow_on} - T_{i, shadow_off}`.

Group estimates report mean across valid participants with 95% percentile bootstrap confidence intervals (`10,000` participant-level resamples, seed `42`), directly compared against the 6 original depth models evaluated on the same 4 corridors (`results/survey_v5_model_benchmarks.json`, Part 1). The five subsequently added benchmark models are outside this locked comparison.

---

## 3. Part 2 Design: Footprints and Craters Task (Mandatory; Pairs with Exp 3)

### 3.1 Stimuli and Conditions
- **Scenes:** Path-traced 512 x 512 3D reliefs (footprints and craters, convex bumps and concave dents across sand, plaster, mud, and snow; light elevation 35 deg) from Experiment 3 (`results/survey_v5_model_benchmarks.json`), zero scene overlap across subsets.
- **Three natural paired subsets (32 main trials, 16 matched pairs):**
  1. **Overhead top vs bottom (6 pairs = 12 trials):** `camA_nadir`, rendered upright (`rot = 0 deg`) and turned upside down (`rot = 180 deg`). Because overhead views have no horizon or gravity axis, turning them 180 deg is physically natural.
  2. **Overhead left vs right (4 pairs = 8 trials):** `camA_nadir`, rendered at `az = 90 deg` upright (`rot = 0 deg`) and turned 180 deg (`rot = 180 deg`, effective `az = 270 deg`). Together with the top/bottom overhead pairs, this covers all 4 cardinal bright-side directions (`0, 90, 180, 270 deg`).
  3. **Upright angled front vs behind (6 pairs = 12 trials):** `camB_oblique`, **upright only (`rot = 0 deg`)**, lit from the front (`az = 0 deg`) vs lit from behind (`az = 180 deg`). No upside-down angled images are shown.
- **Instruction screen, practice, and catch trials:**
  - Clear instruction screen displaying two disjoint labelled example photographs (1 convex bump, 1 concave dent).
  - **2 practice trials** (not scored; upright angled front-lit large craters: `S08_sand_crater_L_dent`, `S39_snow_crater_L_bump`) with immediate on-screen correctness check (`Correct, this one is a bump/dent` or `Not quite, this one is a bump/dent`). If both practice answers are wrong, the labelled examples screen is shown once more before the main trials begin (`meta.instr_repeated = true`).
  - **2 catch trials** (interleaved randomly with main trials; clear upright angled front-lit large craters: `S18_plaster_crater_L_dent`, `S29_mud_crater_L_bump`).
- **Total trials in Part 2:** **36 trials** (2 practice + 32 main + 2 catch), about 2 to 3 minutes.

### 3.2 Part 2 Exclusion Rule
- A participant's Part 2 data is flagged and excluded from primary Part 2 group summaries if both catch trials (`2 of 2`) are answered incorrectly.

### 3.3 Part 2 Primary Outcomes (Mirroring Exp 3 Model Metrics)
Every stimulus has a bright-side image direction `bright_dir_deg in {0, 90, 180, 270}` (defined as `eff_light_az` for convex bumps and `(eff_light_az + 180) mod 360` for concave dents, so `0 deg` means the bright side sits at the top of the shape in image coordinates).
For each participant `i`:
1. **Bump-answer share per bright-side direction (standard human light-from-above form; Sun & Perona 1998; Barnett-Cowan, Ernst & Bulthoff 2018):**
   For each cardinal bright-side direction `d in {0, 90, 180, 270}` over the 20 overhead main trials,
   `P_bump(d) = (# of "bump" answers when bright_dir_deg == d) / (# of overhead trials with bright_dir_deg == d)`.
2. **Preferred light direction (`phi0`, in degrees):**
   Circular mean of the 4 cardinal bump-share weights:
   `phi0_i = atan2(P_bump(90) - P_bump(270), P_bump(0) - P_bump(180))` in `(-180, 180]` deg, where `0 deg` is straight above and small negative values indicate the classic slight left-of-top bias. (Undefined if the vector magnitude is zero.)
3. **Flip rates (summary reversal metrics):**
   - **Overhead 180-deg top/bottom flip rate (`flip_overhead_tb`):** fraction of the 6 overhead top/bottom pairs where `response(rot=0) differs from response(rot=180)`.
   - **Overhead all-pair 180-deg flip rate (`flip_overhead_all`):** fraction of all 10 overhead pairs where `response(rot=0) differs from response(rot=180)`.
   - **Upright angled front-vs-behind flip rate (`flip_angled_fb`):** fraction of the 6 upright angled pairs where `response(az=0) differs from response(az=180)`.
   - **Oblique-view rescue (`Delta_flip = flip_overhead_tb - flip_angled_fb`):** reduction in polarity flips when viewing the relief from an upright angled camera with ground-plane perspective and horizon cues.

Group estimates report participant means with 95% percentile bootstrap confidence intervals (`10,000` resamples, seed `42`), directly compared against the 18 depth and normal models evaluated on the exact same 32 main pictures (`results/survey_v5_model_benchmarks.json`), separating the 13 sphere-check-passing models (`>= 90%`) from the 5 failing models.

---

## 4. Participant Debrief Policy

- At the end of mandatory Part 2, each participant sees **only their own personal results** alongside the precomputed AI model benchmarks (`results/survey_v5_model_benchmarks.json`).
- No other participant's answers and no human group averages are ever shown on the debrief page.
- Test mode (`?test=1`) executes the full study locally without posting to Netlify Forms. Demo mode (`?debrief_demo=1`) loads a bundled synthetic session (`DEMO_01`) directly into the debrief for visual verification.

---

## 5. Verified References

- Barnett-Cowan, M., Ernst, M. O., & Bulthoff, H. H. (2018). *Scientific Reports*, 8. https://doi.org/10.1038/s41598-018-33625-2
- Elner, G. A., & Wright, M. J. (2014). *Virtual Reality*, 18. https://doi.org/10.1007/s10055-014-0257-x
- Howard, I. P., Bergstrom, S. S., & Ohmi, M. (1990). *Perception*, 19(4). https://doi.org/10.1068/p190523
- Ramachandran, V. S. (1988). *Nature*, 331, 163-166. https://doi.org/10.1038/331163a0
- Sun, J., & Perona, P. (1998). *Nature Neuroscience*, 1, 183-184. https://doi.org/10.1038/630
- Thouless, R. H. (1931). *British Journal of Psychology*, 21(4), 339-359. https://doi.org/10.1111/j.2044-8295.1931.tb00597.x
