# Paper Prose Update Notes (For Team Edits)

All figures and supplementary tables in `cv8505_paper_repo` are updated to the final natural-stimulus design (`results/*_final.json`). Paper prose sentences were left untouched for the team to revise. Every outdated paragraph and figure caption is listed below with the exact replacement facts and numbers.

---

## Global Terminology Rules for Team Prose

- **Hypothesis H1 wording:** "Models use cast shadows like people, but some get the effect from shading on the object instead." Evidence: the shadow-off control (`N2`, where Depth Anything models get 43 to 75% of the raw effect from shading on the ball), confirmed by the fully lit room (`N1`).
- **Experiment 2 condition names:** Always use **"shadow off"** and **"shadow on"** (never "floating" or "resting"). Describe "shadow off" as the same control as Experiment 1 `N2`: identical scene and light, only the balls' shadows switched off. Report both the Brunswik ratio (`(R - 1) / (R_GT - 1)`, `% of truth`) and the Thouless ratio (`ln(R) / ln(1.901)`).
- **Removed conditions to omit from prose:** Exp 1 bright floor patch (`L`); Exp 2 6-stage realism ladder (blank, scrambled, Ponzo, wireframe, clay, PBR hall); Exp 3 shaded disc on grey and SUN397 pasted discs (keep ordinary SUN397 rotation fine-tuning global error); Exp 3 upside-down angled footprints (keep upright angled front-vs-behind only); Exp 4 fixed-shading / pure moving-shadow clips.

---

## File-by-File Paragraph Checklist

### `sec/0_abstract.tex`
- **Line 6:** Update corridor sentence to name `shadow off` vs `shadow on` and include Brunswik (`89.7` to `113.4%` of truth for 5 of 6 models) or Thouless (`0.922` to `1.096`) ratios (`R_GT = 1.901`).
- **Line 7:** Update rotation fine-tuning sentence: rotation fine-tuning on ordinary SUN397 photos cuts upside-down global depth error by 55 to 62%, while on 3D footprints the overhead light-from-above prior remains near image top (`DA-V2-L RotFT`: `phi0 = -5.1 deg`, `62.5%` overhead flip; `DA-V2-B RotFT`: `+6.7 deg`, `60.0%` flip; `DA-V2-S RotFT`: `-14.4 deg`, `32.5%` flip).
- **Line 8:** Update moving-light sentence for orbiting sun with 3 poles: signed drift spans `-24.4%` to `+78.9%` of real-motion gain `G` (7 positive, 4 near zero, 3 negative); video models average `+18.1%` signed (`20.4%` mean abs) vs `+18.0%` (`30.9%` mean abs) for single-frame models.

### `sec/1_intro.tex`
- **Line 6:** Replace the Ramachandran "shaded disc" example with overhead 3D footprints/craters or keep only as a brief historical citation to Ramachandran (1988) while making clear our Exp 3 stimuli are 40 path-traced 3D footprints and craters.
- **Line 16:** Align summary clauses with H1 wording (shading on the object via `N2`, confirmed by `N1`), Exp 2 (`shadow off` vs `shadow on`), Exp 3 (footprints + ordinary SUN397 rotation fine-tuning), and Exp 4 (orbiting sun with 3 static poles).

### `sec/3_method.tex`
- **Line 7:** Clarify that Exp 3 uses ordinary SUN397 photos for rotation fine-tuning (`6,141` train, `400` held-out validation, nothing pasted) alongside the 40 Cycles footprints/craters.

### `sec/4_experiments.tex`
- **Figure 2 caption (lines 8-11):** Panel (b) now shows multi-light attenuation (`S2a/S2b/S2c`) and shadow softness (`S3_soft`, 28 deg) across the 9 natural conditions (no bright floor patch).
- **Exp 1 Design (line 18):** Update "10 lighting conditions (3,060 images)" to **"9 natural lighting conditions (2,700 posed images plus 60 empty room backgrounds)"**.
- **Exp 1 Results (line 32):** Remove the final sentence describing the bright floor patch (`L`). Keep all `S1 - N2`, `S1 - N1`, `N2` (43 to 75% shading share in Depth Anything), `S2a/S2b/S2c`, and `S3` results (all unchanged to 4 decimals).
- **Figure 3 caption (lines 38-42):**
  - **(a)** Far-to-near depth ratio `R` under `shadow off` vs `shadow on` across 4 corridors (`R_GT = 1.901`), annotated with Thouless ratio `T = ln(R) / ln(1.901)`.
  - **(b)** Overhead 24-direction bump-answer share by bright-side direction (`0 deg` top to `180 deg` bottom) on the 40 rendered footprints and craters.
  - **(c)** Polarity flip rate for overhead `Cam A` (180-deg turn) vs upright angled `Cropped Cam B` and `Full Cam B` (front light `az = 0` vs back light `az = 180`), showing the `97.3%` local oblique tilt / `2.7%` horizon rescue split across 10 sphere-passing baseline models.
- **Exp 2 Design & Results (lines 48-57):**
  - Replace "floating and resting on the floor with contact shadows" with **"shadow off and shadow on"** (`shadow off` = same control as Exp 1 `N2`, only the balls' shadows switched off).
  - Report both **Brunswik ratio (`% of truth`)** and **Thouless ratio (`ln R / ln 1.901`)**:
    - `Depth Pro`: shadow off `R = 1.504` (56.0%, Thouless `0.636`) -> shadow on `R = 1.941` (104.4%, Thouless `1.032`)
    - `MoGe-2`: `1.298` (33.1%, `0.406`) -> `1.855` (94.9%, `0.962`)
    - `DA3-Large`: `1.285` (31.6%, `0.390`) -> `1.822` (91.2%, `0.934`)
    - `Metric3D v2`: `1.513` (57.0%, `0.645`) -> `1.808` (89.7%, `0.922`)
    - `DA3-Mono-Large`: `1.248` (27.6%, `0.345`) -> `2.022` (113.4%, `1.096`)
    - `ZoeDepth`: `1.129` (14.3%, `0.188`) -> `1.507` (56.3%, `0.638`)
  - Remove line 56 (blank/scrambled/ladder sentence). Note remaining glossy floor reflections in Oak Parquet and Polished Terrazzo once plainly.
- **Exp 3 Photos and fine tuning (lines 61-68):**
  - Remove the shaded-disc-in-30-SUN397-photos protocol and pasted-disc shift numbers (`-12.8`, `-8.7`, `+0.7`).
  - Keep equal-step rotation fine-tuning on ordinary SUN397 photos (`6,141` train, `400` held-out validation, `10,000` steps, 3 seeds): global 180-deg error drops by `54.9%` (`DA-V2-Small`: `0.2886 -> 0.1302`), `55.3%` (`DA-V2-Base`: `0.2449 -> 0.1095`), and `62.0%` (`DA-V2-Large`: `0.2386 -> 0.0906`) while upright correlation stays `>= 0.9955`, yet the fine-tuned checkpoints still show strong overhead light-from-above flips on the 40 footprints (`DA-V2-L RotFT` `62.5%`, `DA-V2-B RotFT` `60.0%`, `DA-V2-S RotFT` `32.5%`, all with `phi0` within 15 deg of top).
- **Exp 3 Footprints and craters (lines 69-75):**
  - Add 24-direction bump-answer share on overhead `Cam A` (e.g., `DA-V2-Large` `90.0%` bump at `0 deg` bright-on-top vs `10.0%` at `180 deg`; `DA3-Mono-Large` `95.0%` vs `20.0%`; `MoGe-2 Normals` `84.2%` vs `25.0%`).
  - Update angled view protocol: angled `Cam B` (full and 256x256 horizon-free crop) is evaluated **upright only**, measuring polarity flips between front light (`az = 0`) and back light (`az = 180`).
  - Update rescue numbers: `DA-V2-Large` drops from `80.0%` (overhead) to `0.0%` (cropped angled) and `12.5%` (full angled); `DA3-Mono-Large` from `77.5%` to `10.0%` / `10.0%`; `MoGe-2 Normals` from `68.8%` to `5.0%` / `10.0%`. Across the 10 sphere-passing baseline models, mean flip drops from **`48.6%`** (overhead `Cam A` 180-deg turn; `47.4%` front-vs-back) to **`21.3%`** (upright cropped `Cam B`) and **`20.5%`** (upright full `Cam B`): **`97.3%`** of the rescue comes from local oblique surface tilt and **`2.7%`** from the horizon.
- **Figure 4 caption (lines 80-84):**
  - **(a)** Orbiting sun with 3 static reference poles (signed drift `% of G` with 95% bootstrap CI across 24 layouts; negative = opposite to shadow motion; `*` DepthCrafter `G = 0.486`).
- **Exp 4 Design & Results (lines 87-99):**
  - Replace fixed-shading/pure-shadow description ("the ball's own pixels do not change", "8.0% to 79.1%", "VDA-L 47.8% -> 20.6%") with the physically **orbiting sun** protocol (both cast shadows and ball shading move together across 24 layouts x 16 frames, unmirrored and mirrored, with 3 static reference poles vs bare floor).
  - Exact signed orbiting-sun + 3 poles results (`% of G` [95% CI]):
    - Negative reversals (3 models): `DA3-Mono-Large` `-24.4% [-38.6, -11.5]`, `DA-V2-Base` `-22.9% [-45.5, -4.5]`, `MoGe-2` `-20.2% [-26.7, -13.6]`
    - Near zero (4 models, 95% CI includes 0): `VDA-Large` `-3.5% [-12.2, +4.4]`, `Depth Pro` `-2.2% [-12.3, +7.4]`, `DA-V2-Large` `-1.1% [-7.9, +4.9]`, `Metric3D v2` `-0.3% [-5.9, +5.3]`
    - Positive illusory drift (7 models): `DepthCrafter` `+19.3% [+14.6, +24.7]` (`G = 0.486`), `DA3-Large` `+33.6% [+12.1, +55.8]`, `VDA-Small` `+38.5% [+28.2, +50.2]`, `DA-V2-Small` `+39.3% [+18.6, +56.2]`, `DPT-Large` `+57.3% [+6.6, +100.2]`, `Marigold` `+60.1% [+41.4, +84.0]`, `ZoeDepth` `+78.9% [+53.3, +110.4]`
  - Poles vs bare floor: adding 3 reference poles shifts drift downward (less positive drift) in **14 of 14 models** (e.g., `DA-V2-Large` `+10.6% -> -1.1%`, `VDA-Large` `+7.8% -> -3.5%`, `DepthCrafter` `+38.6% -> +19.3%`, `DPT-Large` `+93.9% -> +57.3%`).
  - Video vs single-frame comparison: Video (`n = 3`) signed mean `+18.1%` (median `+19.3%`, mean abs `20.4%`) vs single-frame (`n = 11`) signed mean `+18.0%` (median `-0.3%`, mean abs `30.9%`).
- **Human study paragraph (line 118):** Update trial counts to **Survey v5** (Part 1: 4 corridors under `shadow off` vs `shadow on`, 16 main + 3 catch + 2 practice = 21 trials; Part 2: 32 main + 2 catch + 2 practice = 36 trials, overhead and upright angled footprints; locked in `survey/ANALYSIS_PLAN_V5.md`, target `N >= 20`).

### `sec/5_conclusion.tex`
- **Line 5:** Remove "mostly ignore a bright patch in place of a shadow" and update corridor wording to `shadow on` (`89.7` to `113.4%` of truth, Thouless `0.922` to `1.096` for 5 of 6 models).
- **Line 8:** Update rotation-training takeaway to cite footprints (`62.5%` / `60.0%` overhead flip despite 55 to 62% global upside-down error drop on ordinary SUN397 photos) and orbiting-sun moving-light takeaway (`+18.1%` video vs `+18.0%` single-frame signed mean).

### `sec/X_suppl.tex` (Prose & Captions Outside Updated Tables)
- **Line 28 (`tab:bench` caption):** Remove "(15 indoor and 15 outdoor in test)" and state ordinary SUN397 rotation fine-tuning splits (`6,141` train, `400` held-out validation).
- **Lines 58-66 (Score definitions):** Remove bright-patch `L` (line 58), ladder `1.902` (line 60; add Brunswik and Thouless definitions), pasted-disc curvature / gravity share (line 62; keep ordinary SUN397 `L_SSI` and `upright_r`), update Exp 3 footprints (line 64: add 24-dir bump share and upright angled front-vs-back flip), and update Exp 4 (line 66: orbiting sun primary, remove pure-shadow distinction).
- **Line 121 (Sec. B Exp 1 intro):** Remove "the bright patch response (`L`)".
- **Lines 164-176 (Sec. C Exp 2 & Human Study):** Remove 6-stage ladder sentences and update Human Study protocol to **Survey v5** (`ANALYSIS_PLAN_V5.md`: Part 1 = 4 corridors `shadow off` vs `shadow on`, Part 2 = mandatory 32 main + 2 catch + 2 practice footprints overhead + upright angled).
- **Lines 206, 211, 213 (`fig:supp_exp2_survey` captions):** Update subcaptions to match `fig_supp_exp2_corridors.png` (4 corridors Brunswik/Thouless + per-corridor heatmap) and `fig_supp_survey_v5.png` (Survey v5 Part 1 & Part 2).
- **Lines 220-226 (Sec. D Exp 3 intro):** Remove zero-shot DA3 pasted-disc shifts (`-13.9`, `+2.4`), per-seed pasted-disc shifts, and "24 images used in Part 2"; replace with ordinary SUN397 error reduction (55 to 62%) and Survey v5 Part 2 (32 matched images).
- **Line 285 (`fig:supp_exp3_cos` caption):** Describe the 18-model overhead 24-direction bump-share curves by bright-side direction (`0 deg` top to `180 deg` bottom) with preferred direction `phi0` and `R^2`.
- **Lines 292-295 (Sec. E Exp 4 intro):** Remove "both versions" / "main version only the shadows move" framing; describe orbiting sun (+3 poles and bare floor) as the single natural protocol.
- **Lines 384-385 (`fig:supp_exp45` caption):** Update "(a) Exp. 4 orbiting sun with 3 static poles vs. bare floor (14/14 models show lower positive drift with poles)".
