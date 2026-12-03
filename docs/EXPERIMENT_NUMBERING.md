# Experiment Numbering Mapping (SHADE)

On **2026-12-03**, the five SHADE experiments were renumbered so that experiment numbers follow the presentation order, grouped by hypothesis (**H1: Exps 1 and 2**, **H2: Exps 3 and 4**, **H3: Exp 5**). This is a pure relabelling: no stimulus, model prediction, metric, or numeric result was changed.

## Master Mapping Table

| New | Old | Name | Hypothesis | Results JSON | Teaching Notebook | Config | Render Script | Analysis Script | Main Figure Script | Read-Only Archive Folder (Old Name) |
|---:|---:|---|---|---|---|---|---|---|---|---|
| **1** | 1 | Cast shadows (12 rooms, 10 lightings) | **H1** | `results/exp1_cast_shadow_lighting.json` | `notebooks/explain/01_exp1_cast_shadows.ipynb` | `configs/exp1.yaml` | `src/rendering/exp1_rooms.py` | `scripts/analyze_exp1.py` | `src/figures/fig1_exp1_cast_shadow.py` | `blender_cvpr_upgrade/exp1b_lighting/` |
| **2** | 5 | Corridors and contact shadows, 6-stage ladder | **H1** | `results/exp2_corridors_and_ladder.json` | `notebooks/explain/02_exp2_corridors.ipynb` | `configs/exp2.yaml` | `src/rendering/exp2_corridors.py` | `scripts/analyze_exp2.py` | `src/figures/fig2_exp2_corridors_ladder.py` | `blender_cvpr_upgrade/exp5_cycles_emmert/` (and `exp5_cycles_human_survey_v4/`) |
| **3** | 4 | Light from above (`3a`: discs + fine-tuning; `3b`: 40 reliefs) | **H2** | `results/exp3_rotation_and_footprints.json` | `notebooks/explain/03_exp3_light_from_above.ipynb` | `configs/exp3.yaml` | `src/rendering/exp3_footprints.py` | `scripts/analyze_exp3.py` (+ `scripts/finetune_exp3.py`) | `src/figures/fig3_exp3_rotation_footprints.py` | `blender_cvpr_upgrade/exp4b_relief/` (and `checks_A/camB_cropped_stim/`) |
| **4** | 3 | Moving light, still ball (24 layouts, pure + orbiting) | **H2** | `results/exp4_moving_light.json` | `notebooks/explain/04_exp4_moving_light.ipynb` | `configs/exp4.yaml` | `src/rendering/exp4_moving_light.py` | `scripts/analyze_exp4.py` | `src/figures/fig4_exp4_moving_light.py` | `blender_cvpr_upgrade/exp3_cycles_moving_light/` |
| **5** | 2 | Shadow vs size (2x2 across 4 worlds, 52 layouts) | **H3** | `results/exp5_shadow_vs_size_factorial.json` | `notebooks/explain/05_exp5_shadow_vs_size.ipynb` | `configs/exp5.yaml` | `src/rendering/exp5_worlds.py` | `scripts/analyze_exp5.py` | `src/figures/fig5_exp5_factorial.py` | `blender_cvpr_upgrade/exp2b_factorial/full/` |

## Sub-Labels and Human Study Pairing

- Old sub-labels: **Exp 4a -> Exp 3a** (Ramachandran shaded discs on SUN397 + equal-step rotation fine-tuning), **Exp 4b -> Exp 3b** (40 Cycles 3D footprints and craters).
- Human study (`Survey v4`): **Part 1** (6-stage corridor size matching) pairs with **New Exp 2** (old Exp 5); **Part 2** (24 footprints/craters bump-vs-dent) pairs with **New Exp 3** (old Exp 4).
- Locked preregistration: `survey/ANALYSIS_PLAN_V4.md` is kept unchanged; see `survey/ANALYSIS_PLAN_V4_ADDENDUM_NUMBERING.md` dated `2026-12-03`.
- Unchanged non-experiment identifiers: Exp 5 world codes `E1` to `E4`, Exp 1 lighting codes `S1`, `S2a`, `S2b`, `S2c`, `S3_hard`, `S3_med`, `S3_soft`, `N1`, `N2`, `L`, hypotheses `H1` to `H3`, cameras `Cam A` and `Cam B`, layout IDs `L00..`, SUN397 IDs `c003..`, ladder stages `1` to `6`, survey `Part 1` and `Part 2`, and read-only archive paths inside `blender_cvpr_upgrade/`.
