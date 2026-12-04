# Experiment Numbering Mapping (SHADE)

The five SHADE experiments are numbered in presentation order, grouped by hypothesis (**H1: Exps 1 and 2**, **H2: Exps 3 and 4**, **H3: Exp 5**).

## Master Mapping Table

| New | Old | Name | Hypothesis | Final Results JSON | Teaching Notebook | Config | Render Script | Analysis Script | Main Figure Script | Read-Only Archive Folder (Archive Name) |
|---:|---:|---|---|---|---|---|---|---|---|---|
| **1** | 1 | Cast shadows (12 rooms, 9 natural lightings) | **H1** | `results/exp1_cast_shadows_final.json` | `notebooks/explain/01_exp1_cast_shadows.ipynb` | `configs/exp1.yaml` | `src/rendering/exp1_rooms.py` | `scripts/analyze_exp1.py` | `src/figures/fig1_exp1_cast_shadow.py` | `blender_cvpr_upgrade/exp1b_lighting/` |
| **2** | 5 | Corridors (4 corridors, shadow off vs shadow on) | **H1** | `results/exp2_corridors_final.json` | `notebooks/explain/02_exp2_corridors.ipynb` | `configs/exp2.yaml` | `src/rendering/exp2_corridors.py` | `scripts/analyze_exp2.py` | `src/figures/fig2_exp2_corridors.py` | `blender_cvpr_upgrade/exp5_cycles_emmert/` |
| **3** | 4 | Light from above (40 footprints/craters + ordinary SUN397 rotation FT) | **H2** | `results/exp3_light_from_above_final.json` | `notebooks/explain/03_exp3_light_from_above.ipynb` | `configs/exp3.yaml` | `src/rendering/exp3_footprints.py` | `scripts/analyze_exp3.py` (+ `scripts/finetune_exp3.py`) | `src/figures/fig3_exp3_light_from_above.py` | `blender_cvpr_upgrade/exp4b_relief/` (and `checks_A/camB_cropped_stim/`) |
| **4** | 3 | Moving light, still ball (24 layouts, orbiting sun + 3 poles) | **H2** | `results/exp4_moving_light_final.json` | `notebooks/explain/04_exp4_moving_light.ipynb` | `configs/exp4.yaml` | `src/rendering/exp4_moving_light.py` | `scripts/analyze_exp4.py` | `src/figures/fig4_exp4_moving_light.py` | `blender_cvpr_upgrade/exp3_cycles_moving_light/` |
| **5** | 2 | Shadow vs size (2x2 inside 4x5 grid, 4 worlds, 52 layouts) | **H3** | `results/exp5_shadow_vs_size_final.json` | `notebooks/explain/05_exp5_shadow_vs_size.ipynb` | `configs/exp5.yaml` | `src/rendering/exp5_worlds.py` | `scripts/analyze_exp5.py` | `src/figures/fig5_exp5_factorial.py` | `blender_cvpr_upgrade/exp2b_factorial/full/` |

## Human Study Pairing and Stable Identifiers

- **Human study (`Survey v5`, `survey/ANALYSIS_PLAN_V5.md`):** **Part 1** (4 corridors, `shadow off` vs `shadow on`) pairs with **Exp 2** (`results/exp2_corridors_final.json`); **Part 2** (32 footprints/craters, overhead and upright angled) pairs with **Exp 3** (`results/exp3_light_from_above_final.json`).
- **Model benchmark file for Survey v5:** `results/survey_v5_model_benchmarks.json`.
- **Historical preregistration:** `survey/ANALYSIS_PLAN_V4.md` and `survey/ANALYSIS_PLAN_V4_ADDENDUM_NUMBERING.md` stay untouched.
- **Website URLs:** Name-based pages live at `/experiments/cast-shadows/`, `/experiments/corridors/`, `/experiments/light-from-above/`, `/experiments/moving-light/`, and `/experiments/shadow-vs-size/`. Redirect stubs at `/exp1/` through `/exp5/` map each prior numbered link to its matching experiment page.
- **Identifiers never renumbered:** Exp 5 world codes `E1` to `E4`, Exp 1 lighting codes `S1`, `S2a`, `S2b`, `S2c`, `S3_hard`, `S3_med`, `S3_soft`, `N1`, `N2`, hypotheses `H1` to `H3`, cameras `Cam A` and `Cam B`, layout IDs `L00..`, SUN397 IDs `c003..`, survey `Part 1` and `Part 2`, and read-only archive paths inside `blender_cvpr_upgrade/`.
