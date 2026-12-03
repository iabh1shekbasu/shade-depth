# SHADE Experiment Renumbering Inventory (Phase A)

Date: 2026-12-03

Mapping (Old -> New): `1 -> 1` (Cast shadows, H1), `5 -> 2` (Corridors and ladder, H1), `4 -> 3` (`4a -> 3a`, `4b -> 3b`, Light from above, H2), `3 -> 4` (Moving light, H2), `2 -> 5` (Shadow vs size, H3).

Note on unversioned local export folders: `deck_assets_v2/` (10.7 MB zip), `study_assets/` (9.2 MB zip), and `gallery/` (working mirror of website `/gallery`) are not git repositories; the versioned targets below plus `shade_dataset_release/` cover all code, paper, website, gallery, survey, and Dec 15 packaged dataset deliverables.

## Summary Counts per Repo and Category

| Repository / Target | file/folder name | code/import/CLI/key | JSON/YAML/CSV | prose/LaTeX/caption | prose/comment/UI | figure/image/HTML | URL/link/anchor | Total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| shade-depth (cv8508-perceptual-priors) | 53 | 240 | 161 | 531 | 238 | 46 | 59 | 1328 |
| paper (CV-8505-Project-Paper) | 6 | 0 | 0 | 49 | 0 | 0 | 0 | 55 |
| website (CV8505-Project-Results + /gallery) | 36 | 71 | 11457 | 6 | 0 | 186 | 0 | 11756 |
| survey (cv8508-size-task) | 0 | 2 | 1 | 0 | 0 | 0 | 0 | 3 |
| packaged_dataset (shade_dataset_release) | 5 | 0 | 5 | 15 | 0 | 0 | 0 | 25 |
| **TOTAL** | **100** | **313** | **11624** | **601** | **238** | **232** | **59** | **13167** |

## shade-depth (cv8508-perceptual-priors)

Showing 456 representative/matched entries (full repo count: 1328).

| path | line or field | current text | category | proposed new text | rule |
|---|---|---|---|---|---|
| `configs/exp1.yaml` | path | `exp1.yaml` | file/folder name | `(keep: old 1 -> new 1)` | mapping table |
| `configs/exp2.yaml` | path | `exp2.yaml` | file/folder name | `exp5.yaml` | mapping table |
| `configs/exp3.yaml` | path | `exp3.yaml` | file/folder name | `exp4.yaml` | mapping table |
| `configs/exp4.yaml` | path | `exp4.yaml` | file/folder name | `exp3.yaml` | mapping table |
| `configs/exp5.yaml` | path | `exp5.yaml` | file/folder name | `exp2.yaml` | mapping table |
| `notebooks/explain/01_exp1_cast_shadows.ipynb` | path | `01_exp1_cast_shadows.ipynb` | file/folder name | `(keep: old 1 -> new 1)` | mapping table |
| `notebooks/explain/02_exp2_shadow_vs_size.ipynb` | path | `02_exp2_shadow_vs_size.ipynb` | file/folder name | `05_exp5_shadow_vs_size.ipynb` | mapping table |
| `notebooks/explain/03_exp3_moving_light.ipynb` | path | `03_exp3_moving_light.ipynb` | file/folder name | `04_exp4_moving_light.ipynb` | mapping table |
| `notebooks/explain/04_exp4_light_from_above.ipynb` | path | `04_exp4_light_from_above.ipynb` | file/folder name | `03_exp3_light_from_above.ipynb` | mapping table |
| `notebooks/explain/05_exp5_corridors.ipynb` | path | `05_exp5_corridors.ipynb` | file/folder name | `02_exp2_corridors.ipynb` | mapping table |
| `notebooks/explain/html/01_exp1_cast_shadows.html` | path | `01_exp1_cast_shadows.html` | file/folder name | `(keep: old 1 -> new 1)` | mapping table |
| `notebooks/explain/html/02_exp2_shadow_vs_size.html` | path | `02_exp2_shadow_vs_size.html` | file/folder name | `05_exp5_shadow_vs_size.html` | mapping table |
| `notebooks/explain/html/03_exp3_moving_light.html` | path | `03_exp3_moving_light.html` | file/folder name | `04_exp4_moving_light.html` | mapping table |
| `notebooks/explain/html/04_exp4_light_from_above.html` | path | `04_exp4_light_from_above.html` | file/folder name | `03_exp3_light_from_above.html` | mapping table |
| `notebooks/explain/html/05_exp5_corridors.html` | path | `05_exp5_corridors.html` | file/folder name | `02_exp2_corridors.html` | mapping table |
| `results/csv/exp1_cast_shadow_lighting.csv` | path | `exp1_cast_shadow_lighting.csv` | file/folder name | `(keep: old 1 -> new 1)` | mapping table |
| `results/csv/exp2_shadow_vs_size_factorial.csv` | path | `exp2_shadow_vs_size_factorial.csv` | file/folder name | `exp5_shadow_vs_size_factorial.csv` | mapping table |
| `results/csv/exp3_moving_light.csv` | path | `exp3_moving_light.csv` | file/folder name | `exp4_moving_light.csv` | mapping table |
| `results/csv/exp4_footprints_craters.csv` | path | `exp4_footprints_craters.csv` | file/folder name | `exp3_footprints_craters.csv` | mapping table |
| `results/csv/exp4_sun397_rotation.csv` | path | `exp4_sun397_rotation.csv` | file/folder name | `exp3_sun397_rotation.csv` | mapping table |
| `results/csv/exp5_corridors.csv` | path | `exp5_corridors.csv` | file/folder name | `exp2_corridors.csv` | mapping table |
| `results/exp1_cast_shadow_lighting.json` | path | `exp1_cast_shadow_lighting.json` | file/folder name | `(keep: old 1 -> new 1)` | mapping table |
| `results/exp2_shadow_vs_size_factorial.json` | path | `exp2_shadow_vs_size_factorial.json` | file/folder name | `exp5_shadow_vs_size_factorial.json` | mapping table |
| `results/exp3_moving_light.json` | path | `exp3_moving_light.json` | file/folder name | `exp4_moving_light.json` | mapping table |
| `results/exp4_rotation_and_footprints.json` | path | `exp4_rotation_and_footprints.json` | file/folder name | `exp3_rotation_and_footprints.json` | mapping table |
| `results/exp5_corridors_and_ladder.json` | path | `exp5_corridors_and_ladder.json` | file/folder name | `exp2_corridors_and_ladder.json` | mapping table |
| `scripts/analyze_exp1.py` | path | `analyze_exp1.py` | file/folder name | `(keep: old 1 -> new 1)` | mapping table |
| `scripts/analyze_exp2.py` | path | `analyze_exp2.py` | file/folder name | `analyze_exp5.py` | mapping table |
| `scripts/analyze_exp3.py` | path | `analyze_exp3.py` | file/folder name | `analyze_exp4.py` | mapping table |
| `scripts/analyze_exp4.py` | path | `analyze_exp4.py` | file/folder name | `analyze_exp3.py` | mapping table |
| `scripts/analyze_exp5.py` | path | `analyze_exp5.py` | file/folder name | `analyze_exp2.py` | mapping table |
| `scripts/finetune_exp4.py` | path | `finetune_exp4.py` | file/folder name | `finetune_exp3.py` | mapping table |
| `scripts/run_exp1.sh` | path | `run_exp1.sh` | file/folder name | `(keep: old 1 -> new 1)` | mapping table |
| `scripts/run_exp2.sh` | path | `run_exp2.sh` | file/folder name | `run_exp5.sh` | mapping table |
| `scripts/run_exp3.sh` | path | `run_exp3.sh` | file/folder name | `run_exp4.sh` | mapping table |
| `scripts/run_exp4.sh` | path | `run_exp4.sh` | file/folder name | `run_exp3.sh` | mapping table |
| `scripts/run_exp5.sh` | path | `run_exp5.sh` | file/folder name | `run_exp2.sh` | mapping table |
| `scripts/slurm/finetune_exp4.sbatch` | path | `finetune_exp4.sbatch` | file/folder name | `finetune_exp3.sbatch` | mapping table |
| `src/figures/fig1_exp1_cast_shadow.py` | path | `fig1_exp1_cast_shadow.py` | file/folder name | `(keep: old 1 -> new 1)` | mapping table |
| `src/figures/fig2_exp2_factorial.py` | path | `fig2_exp2_factorial.py` | file/folder name | `fig5_exp5_factorial.py` | mapping table |
| `src/figures/fig3_exp3_moving_light.py` | path | `fig3_exp3_moving_light.py` | file/folder name | `fig4_exp4_moving_light.py` | mapping table |
| `src/figures/fig4_exp4_rotation_footprints.py` | path | `fig4_exp4_rotation_footprints.py` | file/folder name | `fig3_exp3_rotation_footprints.py` | mapping table |
| `src/figures/fig5_exp5_corridors_ladder.py` | path | `fig5_exp5_corridors_ladder.py` | file/folder name | `fig2_exp2_corridors_ladder.py` | mapping table |
| `src/measure/exp1_metrics.py` | path | `exp1_metrics.py` | file/folder name | `(keep: old 1 -> new 1)` | mapping table |
| `src/measure/exp2_metrics.py` | path | `exp2_metrics.py` | file/folder name | `exp5_metrics.py` | mapping table |
| `src/measure/exp3_metrics.py` | path | `exp3_metrics.py` | file/folder name | `exp4_metrics.py` | mapping table |
| `src/measure/exp4_metrics.py` | path | `exp4_metrics.py` | file/folder name | `exp3_metrics.py` | mapping table |
| `src/measure/exp5_metrics.py` | path | `exp5_metrics.py` | file/folder name | `exp2_metrics.py` | mapping table |
| `src/rendering/exp1_rooms.py` | path | `exp1_rooms.py` | file/folder name | `(keep: old 1 -> new 1)` | mapping table |
| `src/rendering/exp2_worlds.py` | path | `exp2_worlds.py` | file/folder name | `exp5_worlds.py` | mapping table |
| `src/rendering/exp3_moving_light.py` | path | `exp3_moving_light.py` | file/folder name | `exp4_moving_light.py` | mapping table |
| `src/rendering/exp4_footprints.py` | path | `exp4_footprints.py` | file/folder name | `exp3_footprints.py` | mapping table |
| `src/rendering/exp5_corridors.py` | path | `exp5_corridors.py` | file/folder name | `exp2_corridors.py` | mapping table |
| `README.md` | L17 | `Experiment 4` | prose/LaTeX/caption | `Experiment 3` | single-pass map |
| `README.md` | L27 | `Experiment 5` | URL/link/anchor | `Experiment 2` | single-pass map |
| `README.md` | L27 | `Experiment 5` | URL/link/anchor | `Experiment 2` | single-pass map |
| `README.md` | L46 | `exp1` | prose/LaTeX/caption | `exp@@1@@` | single-pass map |
| `README.md` | L46 | `exp5` | prose/LaTeX/caption | `exp@@5@@` | single-pass map |
| `README.md` | L51 | `Exps 1-5` | prose/LaTeX/caption | `Exps 1-2` | single-pass map |
| `README.md` | L58 | `exp1_rooms` | prose/LaTeX/caption | `exp@@1@@_rooms` | single-pass map |
| `README.md` | L59 | `exp2_worlds` | prose/LaTeX/caption | `exp@@2@@_worlds` | single-pass map |
| `README.md` | L60 | `exp3_moving_light` | prose/LaTeX/caption | `exp@@3@@_moving_light` | single-pass map |
| `README.md` | L61 | `exp4_footprints` | prose/LaTeX/caption | `exp@@4@@_footprints` | single-pass map |
| `README.md` | L62 | `exp5_corridors` | prose/LaTeX/caption | `exp@@5@@_corridors` | single-pass map |
| `README.md` | L72 | `Exp 1-5` | prose/LaTeX/caption | `Exp 1-2` | single-pass map |
| `README.md` | L73 | `analyze_exp1` | prose/LaTeX/caption | `analyze_exp1` | single-pass map |
| `README.md` | L73 | `analyze_exp5` | prose/LaTeX/caption | `analyze_exp2` | single-pass map |
| `README.md` | L74 | `finetune_exp4` | prose/LaTeX/caption | `finetune_exp3` | single-pass map |
| `README.md` | L78 | `run_exp1` | prose/LaTeX/caption | `run_exp1` | single-pass map |
| `README.md` | L78 | `run_exp5` | prose/LaTeX/caption | `run_exp2` | single-pass map |
| `README.md` | L79 | `finetune_exp4` | prose/LaTeX/caption | `finetune_exp3` | single-pass map |
| `README.md` | L117 | `Exp 1` | prose/LaTeX/caption | `Exp 1` | single-pass map |
| `README.md` | L117 | `Exp 5` | prose/LaTeX/caption | `Exp 2` | single-pass map |
| `README.md` | L117 | `analyze_exp1` | prose/LaTeX/caption | `analyze_exp1` | single-pass map |
| `README.md` | L117 | `analyze_exp5` | prose/LaTeX/caption | `analyze_exp2` | single-pass map |
| `README.md` | L117 | `exp1` | prose/LaTeX/caption | `exp@@1@@` | single-pass map |
| `README.md` | L130 | `exp1` | prose/LaTeX/caption | `exp@@1@@` | single-pass map |
| `README.md` | L130 | `exp1` | prose/LaTeX/caption | `exp@@1@@` | single-pass map |
| `README.md` | L130 | `exp2` | prose/LaTeX/caption | `exp@@2@@` | single-pass map |
| `README.md` | L130 | `exp5` | prose/LaTeX/caption | `exp@@5@@` | single-pass map |
| `README.md` | L132 | `exp1` | prose/LaTeX/caption | `exp@@1@@` | single-pass map |
| `README.md` | L132 | `exp2` | prose/LaTeX/caption | `exp@@2@@` | single-pass map |
| `README.md` | L132 | `exp3` | prose/LaTeX/caption | `exp@@3@@` | single-pass map |
| `README.md` | L132 | `exp4` | prose/LaTeX/caption | `exp@@4@@` | single-pass map |
| `README.md` | L132 | `exp5` | prose/LaTeX/caption | `exp@@5@@` | single-pass map |
| `README.md` | L133 | `analyze_exp1` | prose/LaTeX/caption | `analyze_exp1` | single-pass map |
| `README.md` | L133 | `analyze_exp5` | prose/LaTeX/caption | `analyze_exp2` | single-pass map |
| `README.md` | L133 | `analyze_exp4` | prose/LaTeX/caption | `analyze_exp3` | single-pass map |
| `README.md` | L133 | `finetune_exp4` | prose/LaTeX/caption | `finetune_exp3` | single-pass map |
| `README.md` | L133 | `analyze_exp5` | prose/LaTeX/caption | `analyze_exp2` | single-pass map |
| `README.md` | L134 | `finetune_exp4` | prose/LaTeX/caption | `finetune_exp3` | single-pass map |
| `README.md` | L148 | `run_exp1` | prose/LaTeX/caption | `run_exp1` | single-pass map |
| `README.md` | L148 | `analyze_exp1` | prose/LaTeX/caption | `analyze_exp1` | single-pass map |
| `README.md` | L149 | `run_exp2` | prose/LaTeX/caption | `run_exp5` | single-pass map |
| `README.md` | L149 | `analyze_exp2` | prose/LaTeX/caption | `analyze_exp5` | single-pass map |
| `README.md` | L150 | `run_exp3` | prose/LaTeX/caption | `run_exp4` | single-pass map |
| `README.md` | L150 | `analyze_exp3` | prose/LaTeX/caption | `analyze_exp4` | single-pass map |
| `README.md` | L151 | `run_exp4` | prose/LaTeX/caption | `run_exp3` | single-pass map |
| `README.md` | L151 | `analyze_exp4` | prose/LaTeX/caption | `analyze_exp3` | single-pass map |
| `README.md` | L152 | `run_exp5` | prose/LaTeX/caption | `run_exp2` | single-pass map |
| `README.md` | L152 | `analyze_exp5` | prose/LaTeX/caption | `analyze_exp2` | single-pass map |
| `README.md` | L154 | `Experiment 4` | prose/LaTeX/caption | `Experiment 3` | single-pass map |
| `README.md` | L154 | `finetune_exp4` | prose/LaTeX/caption | `finetune_exp3` | single-pass map |
| `README.md` | L154 | `finetune_exp4` | prose/LaTeX/caption | `finetune_exp3` | single-pass map |
| `README.md` | L154 | `finetune_exp4` | prose/LaTeX/caption | `finetune_exp3` | single-pass map |
| `README.md` | L164 | `Exp 1` | prose/LaTeX/caption | `Exp 1` | single-pass map |
| `README.md` | L165 | `Exp 2` | prose/LaTeX/caption | `Exp 5` | single-pass map |
| `README.md` | L166 | `Exp 3` | prose/LaTeX/caption | `Exp 4` | single-pass map |
| `README.md` | L167 | `Exp 4` | prose/LaTeX/caption | `Exp 3` | single-pass map |
| `README.md` | L168 | `Exp 5` | prose/LaTeX/caption | `Exp 2` | single-pass map |
| `THIRD_PARTY.md` | L7 | `Experiments 1, 2, 3, 4` | URL/link/anchor | `Experiments 1, 3, 4, 5` | single-pass map |
| `THIRD_PARTY.md` | L41 | `Experiment 4` | prose/LaTeX/caption | `Experiment 3` | single-pass map |
| `configs/exp1.yaml` | L1 | `Experiment 1` | JSON/YAML/CSV | `Experiment 1` | single-pass map |
| `configs/exp1.yaml` | L2 | `exp1` | JSON/YAML/CSV | `exp@@1@@` | single-pass map |
| `configs/exp1.yaml` | L3 | `exp1_cast_shadow_lighting` | JSON/YAML/CSV | `exp@@1@@_cast_shadow_lighting` | single-pass map |
| `configs/exp1.yaml` | L8 | `exp1` | JSON/YAML/CSV | `exp@@1@@` | single-pass map |
| `configs/exp1.yaml` | L9 | `exp1` | JSON/YAML/CSV | `exp@@1@@` | single-pass map |
| `configs/exp1.yaml` | L10 | `exp1_cast_shadow_lighting` | JSON/YAML/CSV | `exp@@1@@_cast_shadow_lighting` | single-pass map |
| `configs/exp2.yaml` | L1 | `Experiment 2` | JSON/YAML/CSV | `Experiment 5` | single-pass map |
| `configs/exp2.yaml` | L2 | `exp2` | JSON/YAML/CSV | `exp@@2@@` | single-pass map |
| `configs/exp2.yaml` | L3 | `exp2_shadow_vs_size_factorial` | JSON/YAML/CSV | `exp@@2@@_shadow_vs_size_factorial` | single-pass map |
| `configs/exp2.yaml` | L8 | `exp2` | JSON/YAML/CSV | `exp@@2@@` | single-pass map |
| `configs/exp2.yaml` | L9 | `exp2` | JSON/YAML/CSV | `exp@@2@@` | single-pass map |
| `configs/exp2.yaml` | L10 | `exp2_shadow_vs_size_factorial` | JSON/YAML/CSV | `exp@@2@@_shadow_vs_size_factorial` | single-pass map |
| `configs/exp3.yaml` | L1 | `Experiment 3` | JSON/YAML/CSV | `Experiment 4` | single-pass map |
| `configs/exp3.yaml` | L2 | `exp3` | JSON/YAML/CSV | `exp@@3@@` | single-pass map |
| `configs/exp3.yaml` | L3 | `exp3_moving_light` | JSON/YAML/CSV | `exp@@3@@_moving_light` | single-pass map |
| `configs/exp3.yaml` | L8 | `exp3` | JSON/YAML/CSV | `exp@@3@@` | single-pass map |
| `configs/exp3.yaml` | L9 | `exp3` | JSON/YAML/CSV | `exp@@3@@` | single-pass map |
| `configs/exp3.yaml` | L10 | `exp3_moving_light` | JSON/YAML/CSV | `exp@@3@@_moving_light` | single-pass map |
| `configs/exp4.yaml` | L1 | `Experiment 4` | JSON/YAML/CSV | `Experiment 3` | single-pass map |
| `configs/exp4.yaml` | L2 | `exp4` | JSON/YAML/CSV | `exp@@4@@` | single-pass map |
| `configs/exp4.yaml` | L3 | `exp4_rotation_and_footprints` | JSON/YAML/CSV | `exp@@4@@_rotation_and_footprints` | single-pass map |
| `configs/exp4.yaml` | L8 | `exp4` | JSON/YAML/CSV | `exp@@4@@` | single-pass map |
| `configs/exp4.yaml` | L10 | `exp4` | JSON/YAML/CSV | `exp@@4@@` | single-pass map |
| `configs/exp4.yaml` | L11 | `exp4_rotation_and_footprints` | JSON/YAML/CSV | `exp@@4@@_rotation_and_footprints` | single-pass map |
| `configs/exp5.yaml` | L1 | `Experiment 5` | JSON/YAML/CSV | `Experiment 2` | single-pass map |
| `configs/exp5.yaml` | L2 | `exp5` | JSON/YAML/CSV | `exp@@5@@` | single-pass map |
| `configs/exp5.yaml` | L3 | `exp5_corridors_and_ladder` | JSON/YAML/CSV | `exp@@5@@_corridors_and_ladder` | single-pass map |
| `configs/exp5.yaml` | L8 | `exp5` | JSON/YAML/CSV | `exp@@5@@` | single-pass map |
| `configs/exp5.yaml` | L9 | `exp5` | JSON/YAML/CSV | `exp@@5@@` | single-pass map |
| `configs/exp5.yaml` | L10 | `exp5_corridors_and_ladder` | JSON/YAML/CSV | `exp@@5@@_corridors_and_ladder` | single-pass map |
| `docs/DESIGN_DECISIONS.md` | L8 | `Experiments 1 to 5` | prose/LaTeX/caption | `Experiments 1 to 2` | single-pass map |
| `docs/DESIGN_DECISIONS.md` | L12 | `Experiment 1` | prose/LaTeX/caption | `Experiment 1` | single-pass map |
| `docs/DESIGN_DECISIONS.md` | L15 | `Experiment 1` | prose/LaTeX/caption | `Experiment 1` | single-pass map |
| `docs/DESIGN_DECISIONS.md` | L32 | `Experiment 1` | prose/LaTeX/caption | `Experiment 1` | single-pass map |
| `docs/DESIGN_DECISIONS.md` | L49 | `Experiment 2` | prose/LaTeX/caption | `Experiment 5` | single-pass map |
| `docs/DESIGN_DECISIONS.md` | L52 | `Experiment 2` | prose/LaTeX/caption | `Experiment 5` | single-pass map |
| `docs/DESIGN_DECISIONS.md` | L67 | `Experiment 2` | prose/LaTeX/caption | `Experiment 5` | single-pass map |
| `docs/DESIGN_DECISIONS.md` | L88 | `Experiment 3` | prose/LaTeX/caption | `Experiment 4` | single-pass map |
| `docs/DESIGN_DECISIONS.md` | L91 | `Experiment 3` | prose/LaTeX/caption | `Experiment 4` | single-pass map |
| `docs/DESIGN_DECISIONS.md` | L98 | `Exp 3` | prose/LaTeX/caption | `Exp 4` | single-pass map |
| `docs/DESIGN_DECISIONS.md` | L107 | `Experiment 3` | prose/LaTeX/caption | `Experiment 4` | single-pass map |
| `docs/DESIGN_DECISIONS.md` | L122 | `Experiment 4` | prose/LaTeX/caption | `Experiment 3` | single-pass map |
| `docs/DESIGN_DECISIONS.md` | L125 | `Experiment 4` | prose/LaTeX/caption | `Experiment 3` | single-pass map |
| `docs/DESIGN_DECISIONS.md` | L128 | `Experiment 4` | prose/LaTeX/caption | `Experiment 3` | single-pass map |
| `docs/DESIGN_DECISIONS.md` | L135 | `Exp 4` | prose/LaTeX/caption | `Exp 3` | single-pass map |
| `docs/DESIGN_DECISIONS.md` | L169 | `Experiment 5` | prose/LaTeX/caption | `Experiment 2` | single-pass map |
| `docs/DESIGN_DECISIONS.md` | L172 | `Experiment 5` | prose/LaTeX/caption | `Experiment 2` | single-pass map |
| `docs/DESIGN_DECISIONS.md` | L186 | `Experiment 5` | prose/LaTeX/caption | `Experiment 2` | single-pass map |
| *(+296 additional entries in same files)* | ... | ... | ... | ... | single-pass map |

## paper (CV-8505-Project-Paper)

Showing 55 representative/matched entries (full repo count: 55).

| path | line or field | current text | category | proposed new text | rule |
|---|---|---|---|---|---|
| `figures/fig2_exp1_n2_split.pdf` | path | `fig2_exp1_n2_split.pdf` | file/folder name | `fig5_exp1_n2_split.pdf` | mapping table |
| `figures/fig3_exp2_exp3.pdf` | path | `fig3_exp2_exp3.pdf` | file/folder name | `fig4_exp5_exp4.pdf` | mapping table |
| `figures/fig4_exp4_exp5.pdf` | path | `fig4_exp4_exp5.pdf` | file/folder name | `fig3_exp3_exp2.pdf` | mapping table |
| `figures/fig_supp_exp2_worlds_exp3_orbit.pdf` | path | `fig_supp_exp2_worlds_exp3_orbit.pdf` | file/folder name | `fig_supp_exp5_worlds_exp4_orbit.pdf` | mapping table |
| `figures/fig_supp_exp4_cosine.png` | path | `fig_supp_exp4_cosine.png` | file/folder name | `fig_supp_exp3_cosine.png` | mapping table |
| `figures/fig_supp_exp5_ladder.png` | path | `fig_supp_exp5_ladder.png` | file/folder name | `fig_supp_exp2_ladder.png` | mapping table |
| `main.tex` | L33 | `Experiments 1, 2, 3, 5` | prose/LaTeX/caption | `Experiments 1, 2, 4, 5` | single-pass map |
| `main.tex` | L33 | `Experiment 4` | prose/LaTeX/caption | `Experiment 3` | single-pass map |
| `main.tex` | L33 | `Experiment 4` | prose/LaTeX/caption | `Experiment 3` | single-pass map |
| `sec/1_intro.tex` | L16 | `\ref{sec:exp1}` | prose/LaTeX/caption | `\ref{sec:exp1}` | single-pass map |
| `sec/1_intro.tex` | L16 | `\ref{sec:exp2}` | prose/LaTeX/caption | `\ref{sec:exp5}` | single-pass map |
| `sec/1_intro.tex` | L16 | `\ref{sec:exp3}` | prose/LaTeX/caption | `\ref{sec:exp4}` | single-pass map |
| `sec/1_intro.tex` | L16 | `\ref{sec:exp4}` | prose/LaTeX/caption | `\ref{sec:exp3}` | single-pass map |
| `sec/1_intro.tex` | L16 | `\ref{sec:exp5}` | prose/LaTeX/caption | `\ref{sec:exp2}` | single-pass map |
| `sec/4_experiments.tex` | L6 | `fig2_exp1_n2_split` | prose/LaTeX/caption | `fig5_exp1_n2_split` | single-pass map |
| `sec/4_experiments.tex` | L11 | `\label{fig:exp1}` | prose/LaTeX/caption | `\label{fig:exp1}` | single-pass map |
| `sec/4_experiments.tex` | L15 | `\label{sec:exp1}` | prose/LaTeX/caption | `\label{sec:exp1}` | single-pass map |
| `sec/4_experiments.tex` | L24 | `\ref{fig:exp1}` | prose/LaTeX/caption | `\ref{fig:exp1}` | single-pass map |
| `sec/4_experiments.tex` | L31 | `\ref{fig:exp1}` | prose/LaTeX/caption | `\ref{fig:exp1}` | single-pass map |
| `sec/4_experiments.tex` | L36 | `fig3_exp2_exp3` | prose/LaTeX/caption | `fig4_exp5_exp4` | single-pass map |
| `sec/4_experiments.tex` | L42 | `\label{fig:exp23}` | prose/LaTeX/caption | `\label{fig:exp53}` | single-pass map |
| `sec/4_experiments.tex` | L46 | `\label{sec:exp2}` | prose/LaTeX/caption | `\label{sec:exp5}` | single-pass map |
| `sec/4_experiments.tex` | L55 | `\ref{fig:exp23}` | prose/LaTeX/caption | `\ref{fig:exp53}` | single-pass map |
| `sec/4_experiments.tex` | L59 | `\ref{fig:exp23}` | prose/LaTeX/caption | `\ref{fig:exp53}` | single-pass map |
| `sec/4_experiments.tex` | L63 | `\label{sec:exp3}` | prose/LaTeX/caption | `\label{sec:exp4}` | single-pass map |
| `sec/4_experiments.tex` | L70 | `\ref{fig:exp23}` | prose/LaTeX/caption | `\ref{fig:exp53}` | single-pass map |
| `sec/4_experiments.tex` | L77 | `fig4_exp4_exp5` | prose/LaTeX/caption | `fig3_exp3_exp2` | single-pass map |
| `sec/4_experiments.tex` | L83 | `\label{fig:exp45}` | prose/LaTeX/caption | `\label{fig:exp35}` | single-pass map |
| `sec/4_experiments.tex` | L87 | `\label{sec:exp4}` | prose/LaTeX/caption | `\label{sec:exp3}` | single-pass map |
| `sec/4_experiments.tex` | L94 | `\ref{fig:exp45}` | prose/LaTeX/caption | `\ref{fig:exp35}` | single-pass map |
| `sec/4_experiments.tex` | L102 | `\ref{fig:exp45}` | prose/LaTeX/caption | `\ref{fig:exp35}` | single-pass map |
| `sec/4_experiments.tex` | L105 | `\label{sec:exp5}` | prose/LaTeX/caption | `\label{sec:exp2}` | single-pass map |
| `sec/4_experiments.tex` | L112 | `\ref{fig:exp45}` | prose/LaTeX/caption | `\ref{fig:exp35}` | single-pass map |
| `sec/X_suppl.tex` | L119 | `\ref{tab:supp_exp1}` | prose/LaTeX/caption | `\ref{tab:supp_exp1}` | single-pass map |
| `sec/X_suppl.tex` | L119 | `\ref{sec:exp1}` | prose/LaTeX/caption | `\ref{sec:exp1}` | single-pass map |
| `sec/X_suppl.tex` | L146 | `\label{tab:supp_exp1}` | prose/LaTeX/caption | `\label{tab:supp_exp1}` | single-pass map |
| `sec/X_suppl.tex` | L162 | `\ref{tab:supp_exp2}` | prose/LaTeX/caption | `\ref{tab:supp_exp5}` | single-pass map |
| `sec/X_suppl.tex` | L166 | `\ref{fig:supp_exp23}` | prose/LaTeX/caption | `\ref{fig:supp_exp53}` | single-pass map |
| `sec/X_suppl.tex` | L194 | `\label{tab:supp_exp2}` | prose/LaTeX/caption | `\label{tab:supp_exp5}` | single-pass map |
| `sec/X_suppl.tex` | L217 | `fig_supp_exp2_worlds_exp3_orbit` | prose/LaTeX/caption | `fig_supp_exp5_worlds_exp4_orbit` | single-pass map |
| `sec/X_suppl.tex` | L221 | `\label{fig:supp_exp23}` | prose/LaTeX/caption | `\label{fig:supp_exp53}` | single-pass map |
| `sec/X_suppl.tex` | L227 | `\ref{tab:supp_exp3}` | prose/LaTeX/caption | `\ref{tab:supp_exp4}` | single-pass map |
| `sec/X_suppl.tex` | L257 | `\label{tab:supp_exp3}` | prose/LaTeX/caption | `\label{tab:supp_exp4}` | single-pass map |
| `sec/X_suppl.tex` | L263 | `\ref{tab:supp_exp4}` | prose/LaTeX/caption | `\ref{tab:supp_exp3}` | single-pass map |
| `sec/X_suppl.tex` | L267 | `\ref{tab:supp_exp4_fp}` | prose/LaTeX/caption | `\ref{tab:supp_exp3_fp}` | single-pass map |
| `sec/X_suppl.tex` | L269 | `\ref{fig:supp_exp4_cos}` | prose/LaTeX/caption | `\ref{fig:supp_exp3_cos}` | single-pass map |
| `sec/X_suppl.tex` | L287 | `\label{tab:supp_exp4}` | prose/LaTeX/caption | `\label{tab:supp_exp3}` | single-pass map |
| `sec/X_suppl.tex` | L322 | `\label{tab:supp_exp4_fp}` | prose/LaTeX/caption | `\label{tab:supp_exp3_fp}` | single-pass map |
| `sec/X_suppl.tex` | L327 | `fig_supp_exp4_cosine` | prose/LaTeX/caption | `fig_supp_exp3_cosine` | single-pass map |
| `sec/X_suppl.tex` | L329 | `\label{fig:supp_exp4_cos}` | prose/LaTeX/caption | `\label{fig:supp_exp3_cos}` | single-pass map |
| `sec/X_suppl.tex` | L335 | `\ref{tab:supp_exp5}` | prose/LaTeX/caption | `\ref{tab:supp_exp2}` | single-pass map |
| `sec/X_suppl.tex` | L338 | `\ref{fig:supp_exp5_survey}` | prose/LaTeX/caption | `\ref{fig:supp_exp2_survey}` | single-pass map |
| `sec/X_suppl.tex` | L369 | `\label{tab:supp_exp5}` | prose/LaTeX/caption | `\label{tab:supp_exp2}` | single-pass map |
| `sec/X_suppl.tex` | L376 | `fig_supp_exp5_ladder` | prose/LaTeX/caption | `fig_supp_exp2_ladder` | single-pass map |
| `sec/X_suppl.tex` | L385 | `\label{fig:supp_exp5_survey}` | prose/LaTeX/caption | `\label{fig:supp_exp2_survey}` | single-pass map |

## website (CV8505-Project-Results + /gallery)

Showing 368 representative/matched entries (full repo count: 11756).

| path | line or field | current text | category | proposed new text | rule |
|---|---|---|---|---|---|
| `data/exp1_cast_shadow_lighting.json` | path | `exp1_cast_shadow_lighting.json` | file/folder name | `(keep: old 1 -> new 1)` | mapping table |
| `data/exp2_shadow_vs_size_factorial.json` | path | `exp2_shadow_vs_size_factorial.json` | file/folder name | `exp5_shadow_vs_size_factorial.json` | mapping table |
| `data/exp3_moving_light.json` | path | `exp3_moving_light.json` | file/folder name | `exp4_moving_light.json` | mapping table |
| `data/exp4_rotation_and_footprints.json` | path | `exp4_rotation_and_footprints.json` | file/folder name | `exp3_rotation_and_footprints.json` | mapping table |
| `data/exp5_corridors_and_ladder.json` | path | `exp5_corridors_and_ladder.json` | file/folder name | `exp2_corridors_and_ladder.json` | mapping table |
| `gallery/media/exp1` | path | `exp1` | file/folder name | `(keep: old 1 -> new 1)` | mapping table |
| `gallery/media/exp2` | path | `exp2` | file/folder name | `exp5` | mapping table |
| `gallery/media/exp3` | path | `exp3` | file/folder name | `exp4` | mapping table |
| `gallery/media/exp4` | path | `exp4` | file/folder name | `exp3` | mapping table |
| `gallery/media/exp5` | path | `exp5` | file/folder name | `exp2` | mapping table |
| `img/figures/exp1_3family_same_image.png` | path | `exp1_3family_same_image.png` | file/folder name | `(keep: old 1 -> new 1)` | mapping table |
| `img/figures/exp1_4panel_da2l_S1.png` | path | `exp1_4panel_da2l_S1.png` | file/folder name | `(keep: old 1 -> new 1)` | mapping table |
| `img/figures/exp1_4panel_depthpro_S1.png` | path | `exp1_4panel_depthpro_S1.png` | file/folder name | `(keep: old 1 -> new 1)` | mapping table |
| `img/figures/exp1_lighting_conditions_room01.png` | path | `exp1_lighting_conditions_room01.png` | file/folder name | `(keep: old 1 -> new 1)` | mapping table |
| `img/figures/exp1_n1_whole_floor_check.png` | path | `exp1_n1_whole_floor_check.png` | file/folder name | `(keep: old 1 -> new 1)` | mapping table |
| `img/figures/exp1_n2_lighting_decomposition.png` | path | `exp1_n2_lighting_decomposition.png` | file/folder name | `(keep: old 1 -> new 1)` | mapping table |
| `img/figures/exp1_softness_and_L.png` | path | `exp1_softness_and_L.png` | file/folder name | `(keep: old 1 -> new 1)` | mapping table |
| `img/figures/exp1_ws_and_multilight.png` | path | `exp1_ws_and_multilight.png` | file/folder name | `(keep: old 1 -> new 1)` | mapping table |
| `img/figures/exp2_3family_same_image.png` | path | `exp2_3family_same_image.png` | file/folder name | `exp5_3family_same_image.png` | mapping table |
| `img/figures/exp2_core_2x2.png` | path | `exp2_core_2x2.png` | file/folder name | `exp5_core_2x2.png` | mapping table |
| `img/figures/exp2_strength_grid.png` | path | `exp2_strength_grid.png` | file/folder name | `exp5_strength_grid.png` | mapping table |
| `img/figures/exp2_world_differences.png` | path | `exp2_world_differences.png` | file/folder name | `exp5_world_differences.png` | mapping table |
| `img/figures/exp2_worlds_and_grid.png` | path | `exp2_worlds_and_grid.png` | file/folder name | `exp5_worlds_and_grid.png` | mapping table |
| `img/figures/exp3_orbiting_sun_14models.png` | path | `exp3_orbiting_sun_14models.png` | file/folder name | `exp4_orbiting_sun_14models.png` | mapping table |
| `img/figures/exp3_pure_shadows_14models.png` | path | `exp3_pure_shadows_14models.png` | file/folder name | `exp4_pure_shadows_14models.png` | mapping table |
| `img/figures/exp4_equal_step_finetuning.png` | path | `exp4_equal_step_finetuning.png` | file/folder name | `exp3_equal_step_finetuning.png` | mapping table |
| `img/figures/exp4_footprints_24az_cosine.png` | path | `exp4_footprints_24az_cosine.png` | file/folder name | `exp3_footprints_24az_cosine.png` | mapping table |
| `img/figures/exp4_footprints_3family_same_image.png` | path | `exp4_footprints_3family_same_image.png` | file/folder name | `exp3_footprints_3family_same_image.png` | mapping table |
| `img/figures/exp4_footprints_4panel_da2l.png` | path | `exp4_footprints_4panel_da2l.png` | file/folder name | `exp3_footprints_4panel_da2l.png` | mapping table |
| `img/figures/exp4_footprints_4panel_metric3d.png` | path | `exp4_footprints_4panel_metric3d.png` | file/folder name | `exp3_footprints_4panel_metric3d.png` | mapping table |
| `img/figures/exp4_footprints_acc_flip.png` | path | `exp4_footprints_acc_flip.png` | file/folder name | `exp3_footprints_acc_flip.png` | mapping table |
| `img/figures/exp4_footprints_cropped_control.png` | path | `exp4_footprints_cropped_control.png` | file/folder name | `exp3_footprints_cropped_control.png` | mapping table |
| `img/figures/exp4_footprints_elevation_sweep.png` | path | `exp4_footprints_elevation_sweep.png` | file/folder name | `exp3_footprints_elevation_sweep.png` | mapping table |
| `img/figures/exp4_footprints_renders_grid.png` | path | `exp4_footprints_renders_grid.png` | file/folder name | `exp3_footprints_renders_grid.png` | mapping table |
| `img/figures/exp4_raw_sign_sanity_check.png` | path | `exp4_raw_sign_sanity_check.png` | file/folder name | `exp3_raw_sign_sanity_check.png` | mapping table |
| `img/figures/exp5_corridors_and_ladder.png` | path | `exp5_corridors_and_ladder.png` | file/folder name | `exp2_corridors_and_ladder.png` | mapping table |
| `README.md` | L14 | `Experiments 1 to 5` | prose/LaTeX/caption | `Experiments 1 to 2` | single-pass map |
| `README.md` | L18 | `exp1_cast_shadow_lighting` | prose/LaTeX/caption | `exp@@1@@_cast_shadow_lighting` | single-pass map |
| `README.md` | L18 | `exp2_shadow_vs_size_factorial` | prose/LaTeX/caption | `exp@@2@@_shadow_vs_size_factorial` | single-pass map |
| `README.md` | L18 | `exp3_moving_light` | prose/LaTeX/caption | `exp@@3@@_moving_light` | single-pass map |
| `README.md` | L18 | `exp4_rotation_and_footprints` | prose/LaTeX/caption | `exp@@4@@_rotation_and_footprints` | single-pass map |
| `README.md` | L18 | `exp5_corridors_and_ladder` | prose/LaTeX/caption | `exp@@5@@_corridors_and_ladder` | single-pass map |
| `data/exp1_cast_shadow_lighting.json` | L2 | `exp1_cast_shadow_lighting` | JSON/YAML/CSV | `exp@@1@@_cast_shadow_lighting` | single-pass map |
| `data/exp2_shadow_vs_size_factorial.json` | L2 | `exp2_shadow_vs_size_factorial` | JSON/YAML/CSV | `exp@@2@@_shadow_vs_size_factorial` | single-pass map |
| `data/exp3_moving_light.json` | L2 | `exp3_moving_light` | JSON/YAML/CSV | `exp@@3@@_moving_light` | single-pass map |
| `data/exp4_rotation_and_footprints.json` | L2 | `exp4_rotation_and_footprints` | JSON/YAML/CSV | `exp@@4@@_rotation_and_footprints` | single-pass map |
| `data/exp5_corridors_and_ladder.json` | L2 | `exp5_corridors_and_ladder` | JSON/YAML/CSV | `exp@@5@@_corridors_and_ladder` | single-pass map |
| `data/models_21_roster.json` | L15 | `Exp 1` | JSON/YAML/CSV | `Exp 1` | single-pass map |
| `data/models_21_roster.json` | L16 | `Exp 2` | JSON/YAML/CSV | `Exp 5` | single-pass map |
| `data/models_21_roster.json` | L17 | `Exp 3` | JSON/YAML/CSV | `Exp 4` | single-pass map |
| `data/models_21_roster.json` | L18 | `Exp 4` | JSON/YAML/CSV | `Exp 3` | single-pass map |
| `data/models_21_roster.json` | L30 | `Exp 1` | JSON/YAML/CSV | `Exp 1` | single-pass map |
| `data/models_21_roster.json` | L31 | `Exp 2` | JSON/YAML/CSV | `Exp 5` | single-pass map |
| `data/models_21_roster.json` | L32 | `Exp 3` | JSON/YAML/CSV | `Exp 4` | single-pass map |
| `data/models_21_roster.json` | L33 | `Exp 4` | JSON/YAML/CSV | `Exp 3` | single-pass map |
| `data/models_21_roster.json` | L45 | `Exp 1` | JSON/YAML/CSV | `Exp 1` | single-pass map |
| `data/models_21_roster.json` | L46 | `Exp 2` | JSON/YAML/CSV | `Exp 5` | single-pass map |
| `data/models_21_roster.json` | L47 | `Exp 3` | JSON/YAML/CSV | `Exp 4` | single-pass map |
| `data/models_21_roster.json` | L48 | `Exp 4` | JSON/YAML/CSV | `Exp 3` | single-pass map |
| `data/models_21_roster.json` | L60 | `Exp 1` | JSON/YAML/CSV | `Exp 1` | single-pass map |
| `data/models_21_roster.json` | L61 | `Exp 2` | JSON/YAML/CSV | `Exp 5` | single-pass map |
| `data/models_21_roster.json` | L62 | `Exp 3` | JSON/YAML/CSV | `Exp 4` | single-pass map |
| `data/models_21_roster.json` | L63 | `Exp 4` | JSON/YAML/CSV | `Exp 3` | single-pass map |
| `data/models_21_roster.json` | L64 | `Exp 5` | JSON/YAML/CSV | `Exp 2` | single-pass map |
| `data/models_21_roster.json` | L76 | `Exp 1` | JSON/YAML/CSV | `Exp 1` | single-pass map |
| `data/models_21_roster.json` | L77 | `Exp 2` | JSON/YAML/CSV | `Exp 5` | single-pass map |
| `data/models_21_roster.json` | L78 | `Exp 3` | JSON/YAML/CSV | `Exp 4` | single-pass map |
| `data/models_21_roster.json` | L79 | `Exp 4` | JSON/YAML/CSV | `Exp 3` | single-pass map |
| `data/models_21_roster.json` | L80 | `Exp 5` | JSON/YAML/CSV | `Exp 2` | single-pass map |
| `data/models_21_roster.json` | L92 | `Exp 1` | JSON/YAML/CSV | `Exp 1` | single-pass map |
| `data/models_21_roster.json` | L93 | `Exp 2` | JSON/YAML/CSV | `Exp 5` | single-pass map |
| `data/models_21_roster.json` | L94 | `Exp 3` | JSON/YAML/CSV | `Exp 4` | single-pass map |
| `data/models_21_roster.json` | L95 | `Exp 4` | JSON/YAML/CSV | `Exp 3` | single-pass map |
| `data/models_21_roster.json` | L107 | `Exp 1` | JSON/YAML/CSV | `Exp 1` | single-pass map |
| `data/models_21_roster.json` | L108 | `Exp 2` | JSON/YAML/CSV | `Exp 5` | single-pass map |
| `data/models_21_roster.json` | L109 | `Exp 3` | JSON/YAML/CSV | `Exp 4` | single-pass map |
| `data/models_21_roster.json` | L110 | `Exp 4` | JSON/YAML/CSV | `Exp 3` | single-pass map |
| `data/models_21_roster.json` | L111 | `Exp 5` | JSON/YAML/CSV | `Exp 2` | single-pass map |
| `data/models_21_roster.json` | L123 | `Exp 1` | JSON/YAML/CSV | `Exp 1` | single-pass map |
| `data/models_21_roster.json` | L124 | `Exp 2` | JSON/YAML/CSV | `Exp 5` | single-pass map |
| `data/models_21_roster.json` | L125 | `Exp 3` | JSON/YAML/CSV | `Exp 4` | single-pass map |
| `data/models_21_roster.json` | L126 | `Exp 4` | JSON/YAML/CSV | `Exp 3` | single-pass map |
| `data/models_21_roster.json` | L127 | `Exp 5` | JSON/YAML/CSV | `Exp 2` | single-pass map |
| `data/models_21_roster.json` | L139 | `Exp 1` | JSON/YAML/CSV | `Exp 1` | single-pass map |
| `data/models_21_roster.json` | L140 | `Exp 2` | JSON/YAML/CSV | `Exp 5` | single-pass map |
| `data/models_21_roster.json` | L141 | `Exp 3` | JSON/YAML/CSV | `Exp 4` | single-pass map |
| `data/models_21_roster.json` | L142 | `Exp 4` | JSON/YAML/CSV | `Exp 3` | single-pass map |
| `data/models_21_roster.json` | L143 | `Exp 5` | JSON/YAML/CSV | `Exp 2` | single-pass map |
| `data/models_21_roster.json` | L155 | `Exp 1` | JSON/YAML/CSV | `Exp 1` | single-pass map |
| `data/models_21_roster.json` | L156 | `Exp 2` | JSON/YAML/CSV | `Exp 5` | single-pass map |
| `data/models_21_roster.json` | L157 | `Exp 3` | JSON/YAML/CSV | `Exp 4` | single-pass map |
| `data/models_21_roster.json` | L158 | `Exp 4` | JSON/YAML/CSV | `Exp 3` | single-pass map |
| `data/models_21_roster.json` | L159 | `Exp 5` | JSON/YAML/CSV | `Exp 2` | single-pass map |
| `data/models_21_roster.json` | L171 | `Exp 1` | JSON/YAML/CSV | `Exp 1` | single-pass map |
| `data/models_21_roster.json` | L172 | `Exp 2` | JSON/YAML/CSV | `Exp 5` | single-pass map |
| `data/models_21_roster.json` | L173 | `Exp 3` | JSON/YAML/CSV | `Exp 4` | single-pass map |
| `data/models_21_roster.json` | L174 | `Exp 4` | JSON/YAML/CSV | `Exp 3` | single-pass map |
| `data/models_21_roster.json` | L186 | `Exp 2` | JSON/YAML/CSV | `Exp 5` | single-pass map |
| `data/models_21_roster.json` | L187 | `Exp 3` | JSON/YAML/CSV | `Exp 4` | single-pass map |
| `data/models_21_roster.json` | L199 | `Exp 2` | JSON/YAML/CSV | `Exp 5` | single-pass map |
| `data/models_21_roster.json` | L200 | `Exp 3` | JSON/YAML/CSV | `Exp 4` | single-pass map |
| `data/models_21_roster.json` | L212 | `Exp 2` | JSON/YAML/CSV | `Exp 5` | single-pass map |
| `data/models_21_roster.json` | L213 | `Exp 3` | JSON/YAML/CSV | `Exp 4` | single-pass map |
| `data/models_21_roster.json` | L225 | `Exp 4` | JSON/YAML/CSV | `Exp 3` | single-pass map |
| `data/models_21_roster.json` | L237 | `Exp 4` | JSON/YAML/CSV | `Exp 3` | single-pass map |
| `data/models_21_roster.json` | L249 | `Exp 4` | JSON/YAML/CSV | `Exp 3` | single-pass map |
| `data/models_21_roster.json` | L261 | `Exp 4` | JSON/YAML/CSV | `Exp 3` | single-pass map |
| `data/models_21_roster.json` | L273 | `Exp 4` | JSON/YAML/CSV | `Exp 3` | single-pass map |
| `data/models_21_roster.json` | L285 | `Exp 4` | JSON/YAML/CSV | `Exp 3` | single-pass map |
| `data/models_21_roster.json` | L297 | `Exp 4` | JSON/YAML/CSV | `Exp 3` | single-pass map |
| `data/results.js` | L1 | `Exp 1` | code/import/CLI/key | `Exp 1` | single-pass map |
| `data/results.js` | L1 | `Exp 2` | code/import/CLI/key | `Exp 5` | single-pass map |
| `data/results.js` | L1 | `Exp 3` | code/import/CLI/key | `Exp 4` | single-pass map |
| `data/results.js` | L1 | `Exp 4` | code/import/CLI/key | `Exp 3` | single-pass map |
| `data/results.js` | L1 | `Exp 1` | code/import/CLI/key | `Exp 1` | single-pass map |
| `data/results.js` | L1 | `Exp 2` | code/import/CLI/key | `Exp 5` | single-pass map |
| `data/results.js` | L1 | `Exp 3` | code/import/CLI/key | `Exp 4` | single-pass map |
| `data/results.js` | L1 | `Exp 4` | code/import/CLI/key | `Exp 3` | single-pass map |
| `data/results.js` | L1 | `Exp 1` | code/import/CLI/key | `Exp 1` | single-pass map |
| `data/results.js` | L1 | `Exp 2` | code/import/CLI/key | `Exp 5` | single-pass map |
| `data/results.js` | L1 | `Exp 3` | code/import/CLI/key | `Exp 4` | single-pass map |
| `data/results.js` | L1 | `Exp 4` | code/import/CLI/key | `Exp 3` | single-pass map |
| `data/results.js` | L1 | `Exp 1` | code/import/CLI/key | `Exp 1` | single-pass map |
| `data/results.js` | L1 | `Exp 2` | code/import/CLI/key | `Exp 5` | single-pass map |
| `data/results.js` | L1 | `Exp 3` | code/import/CLI/key | `Exp 4` | single-pass map |
| `data/results.js` | L1 | `Exp 4` | code/import/CLI/key | `Exp 3` | single-pass map |
| `data/results.js` | L1 | `Exp 5` | code/import/CLI/key | `Exp 2` | single-pass map |
| `data/results.js` | L1 | `Exp 1` | code/import/CLI/key | `Exp 1` | single-pass map |
| `data/results.js` | L1 | `Exp 2` | code/import/CLI/key | `Exp 5` | single-pass map |
| `data/results.js` | L1 | `Exp 3` | code/import/CLI/key | `Exp 4` | single-pass map |
| `data/results.js` | L1 | `Exp 4` | code/import/CLI/key | `Exp 3` | single-pass map |
| `data/results.js` | L1 | `Exp 5` | code/import/CLI/key | `Exp 2` | single-pass map |
| `data/results.js` | L1 | `Exp 1` | code/import/CLI/key | `Exp 1` | single-pass map |
| `data/results.js` | L1 | `Exp 2` | code/import/CLI/key | `Exp 5` | single-pass map |
| `data/results.js` | L1 | `Exp 3` | code/import/CLI/key | `Exp 4` | single-pass map |
| `data/results.js` | L1 | `Exp 4` | code/import/CLI/key | `Exp 3` | single-pass map |
| `data/results.js` | L1 | `Exp 1` | code/import/CLI/key | `Exp 1` | single-pass map |
| `data/results.js` | L1 | `Exp 2` | code/import/CLI/key | `Exp 5` | single-pass map |
| `data/results.js` | L1 | `Exp 3` | code/import/CLI/key | `Exp 4` | single-pass map |
| `data/results.js` | L1 | `Exp 4` | code/import/CLI/key | `Exp 3` | single-pass map |
| `data/results.js` | L1 | `Exp 5` | code/import/CLI/key | `Exp 2` | single-pass map |
| `data/results.js` | L1 | `Exp 1` | code/import/CLI/key | `Exp 1` | single-pass map |
| `data/results.js` | L1 | `Exp 2` | code/import/CLI/key | `Exp 5` | single-pass map |
| `data/results.js` | L1 | `Exp 3` | code/import/CLI/key | `Exp 4` | single-pass map |
| `data/results.js` | L1 | `Exp 4` | code/import/CLI/key | `Exp 3` | single-pass map |
| `data/results.js` | L1 | `Exp 5` | code/import/CLI/key | `Exp 2` | single-pass map |
| `data/results.js` | L1 | `Exp 1` | code/import/CLI/key | `Exp 1` | single-pass map |
| `data/results.js` | L1 | `Exp 2` | code/import/CLI/key | `Exp 5` | single-pass map |
| `data/results.js` | L1 | `Exp 3` | code/import/CLI/key | `Exp 4` | single-pass map |
| `data/results.js` | L1 | `Exp 4` | code/import/CLI/key | `Exp 3` | single-pass map |
| `data/results.js` | L1 | `Exp 5` | code/import/CLI/key | `Exp 2` | single-pass map |
| `data/results.js` | L1 | `Exp 1` | code/import/CLI/key | `Exp 1` | single-pass map |
| `data/results.js` | L1 | `Exp 2` | code/import/CLI/key | `Exp 5` | single-pass map |
| `data/results.js` | L1 | `Exp 3` | code/import/CLI/key | `Exp 4` | single-pass map |
| `data/results.js` | L1 | `Exp 4` | code/import/CLI/key | `Exp 3` | single-pass map |
| `data/results.js` | L1 | `Exp 5` | code/import/CLI/key | `Exp 2` | single-pass map |
| `data/results.js` | L1 | `Exp 1` | code/import/CLI/key | `Exp 1` | single-pass map |
| `data/results.js` | L1 | `Exp 2` | code/import/CLI/key | `Exp 5` | single-pass map |
| `data/results.js` | L1 | `Exp 3` | code/import/CLI/key | `Exp 4` | single-pass map |
| `data/results.js` | L1 | `Exp 4` | code/import/CLI/key | `Exp 3` | single-pass map |
| *(+208 additional entries in same files)* | ... | ... | ... | ... | single-pass map |

## survey (cv8508-size-task)

Showing 3 representative/matched entries (full repo count: 3).

| path | line or field | current text | category | proposed new text | rule |
|---|---|---|---|---|---|
| `debrief_v4.js` | L3 | `exp5_corridors_and_ladder` | code/import/CLI/key | `exp@@5@@_corridors_and_ladder` | single-pass map |
| `model_benchmarks_v4.js` | L1 | `exp5_corridors_and_ladder` | code/import/CLI/key | `exp@@5@@_corridors_and_ladder` | single-pass map |
| `model_benchmarks_v4.json` | L5 | `exp5_corridors_and_ladder` | JSON/YAML/CSV | `exp@@5@@_corridors_and_ladder` | single-pass map |

## packaged_dataset (shade_dataset_release)

Showing 25 representative/matched entries (full repo count: 25).

| path | line or field | current text | category | proposed new text | rule |
|---|---|---|---|---|---|
| `exp1_stim_v1.tar.gz` | path | `exp1_stim_v1.tar.gz` | file/folder name | `exp@@1@@_stim_v1.tar.gz` | mapping table |
| `exp2_stim_v1.tar.gz` | path | `exp2_stim_v1.tar.gz` | file/folder name | `exp@@2@@_stim_v1.tar.gz` | mapping table |
| `exp3_stim_v1.tar.gz` | path | `exp3_stim_v1.tar.gz` | file/folder name | `exp@@3@@_stim_v1.tar.gz` | mapping table |
| `exp4_stim_v1.tar.gz` | path | `exp4_stim_v1.tar.gz` | file/folder name | `exp@@4@@_stim_v1.tar.gz` | mapping table |
| `exp5_stim_v1.tar.gz` | path | `exp5_stim_v1.tar.gz` | file/folder name | `exp@@5@@_stim_v1.tar.gz` | mapping table |
| `README.md` | L26 | `exp1_stim_v1` | prose/LaTeX/caption | `exp@@1@@_stim_v1` | single-pass map |
| `README.md` | L26 | `Exp 1` | prose/LaTeX/caption | `Exp 1` | single-pass map |
| `README.md` | L27 | `exp2_stim_v1` | prose/LaTeX/caption | `exp@@2@@_stim_v1` | single-pass map |
| `README.md` | L27 | `Exp 2` | prose/LaTeX/caption | `Exp 5` | single-pass map |
| `README.md` | L28 | `exp3_stim_v1` | prose/LaTeX/caption | `exp@@3@@_stim_v1` | single-pass map |
| `README.md` | L28 | `Exp 3` | prose/LaTeX/caption | `Exp 4` | single-pass map |
| `README.md` | L29 | `exp4_stim_v1` | prose/LaTeX/caption | `exp@@4@@_stim_v1` | single-pass map |
| `README.md` | L29 | `Exp 4` | prose/LaTeX/caption | `Exp 3` | single-pass map |
| `README.md` | L30 | `exp5_stim_v1` | prose/LaTeX/caption | `exp@@5@@_stim_v1` | single-pass map |
| `README.md` | L30 | `Exp 5` | prose/LaTeX/caption | `Exp 2` | single-pass map |
| `SHA256SUMS.txt` | L1 | `exp1_stim_v1` | prose/LaTeX/caption | `exp@@1@@_stim_v1` | single-pass map |
| `SHA256SUMS.txt` | L2 | `exp2_stim_v1` | prose/LaTeX/caption | `exp@@2@@_stim_v1` | single-pass map |
| `SHA256SUMS.txt` | L3 | `exp3_stim_v1` | prose/LaTeX/caption | `exp@@3@@_stim_v1` | single-pass map |
| `SHA256SUMS.txt` | L4 | `exp4_stim_v1` | prose/LaTeX/caption | `exp@@4@@_stim_v1` | single-pass map |
| `SHA256SUMS.txt` | L5 | `exp5_stim_v1` | prose/LaTeX/caption | `exp@@5@@_stim_v1` | single-pass map |
| `release_manifest.json` | L2 | `exp1_stim_v1` | JSON/YAML/CSV | `exp@@1@@_stim_v1` | single-pass map |
| `release_manifest.json` | L7 | `exp2_stim_v1` | JSON/YAML/CSV | `exp@@2@@_stim_v1` | single-pass map |
| `release_manifest.json` | L12 | `exp3_stim_v1` | JSON/YAML/CSV | `exp@@3@@_stim_v1` | single-pass map |
| `release_manifest.json` | L17 | `exp4_stim_v1` | JSON/YAML/CSV | `exp@@4@@_stim_v1` | single-pass map |
| `release_manifest.json` | L22 | `exp5_stim_v1` | JSON/YAML/CSV | `exp@@5@@_stim_v1` | single-pass map |

## Left Unchanged on Purpose

| location | pattern / scope | example text | reason |
|---|---|---|---|
| `shade-depth (cv8508-perceptual-priors): README.md (L21)` | Lighting codes S1..L | `N2` | Exp 1 lighting condition codes |
| `shade-depth (cv8508-perceptual-priors): README.md (L61)` | Camera names Cam A/B | `Cam A` | Exp 3b camera view labels Cam A / Cam B |
| `shade-depth (cv8508-perceptual-priors): README.md (L81)` | Survey Part 1 / Part 2 | `Part 2` | Human survey Part 1 (pairs with New Exp 2) / Part 2 (pairs with New Exp 3) |
| `shade-depth (cv8508-perceptual-priors): configs/exp1.yaml (L1)` | Hypotheses H1..H3 | `H1` | Hypothesis labels H1 to H3 |
| `shade-depth (cv8508-perceptual-priors): configs/exp2.yaml (L22)` | World codes E1..E4 | `E1_kersten_room` | Exp 5 world codes E1 to E4 (Kersten room, open lawn, open wood planks, granite cobblestone |
| `shade-depth (cv8508-perceptual-priors): configs/sun397_test_manifest.json (L3)` | SUN397 IDs | `c003` | SUN397 photo manifest IDs |
| `shade-depth (cv8508-perceptual-priors): docs/DESIGN_DECISIONS.md (L201)` | Locked survey version string | `cycles-size-task-v4` | Locked survey JSON version field for saved responses compatibility |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/00_index.ipynb (cell 0 L41)` | archive ref | `2. Make sure the packaged SHADE dataset is unpacked into `data/` (or set `SHADE_DATA_DIR=/` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/01_exp1_cast_shadows.ipynb (cell` | archive ref | `str(REPO_ROOT.parent / "blender_cvpr_upgrade"),` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/01_exp1_cast_shadows.ipynb (cell` | archive ref | `ARCHIVE_DIR / "exp1b_lighting" / "stim" if ARCHIVE_DIR else None,` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/01_exp1_cast_shadows.ipynb (cell` | archive ref | `EXP1_ARCHIVE_RESULTS = (ARCHIVE_DIR / "exp1b_lighting" / "results.json") if (ARCHIVE_DIR a` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/01_exp1_cast_shadows.ipynb (cell` | archive ref | `raise RuntimeError("Missing both packaged per_room_readouts.json and archive exp1b_lightin` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/02_exp2_shadow_vs_size.ipynb (ce` | archive ref | `str(REPO_ROOT.parent / "blender_cvpr_upgrade"),` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/02_exp2_shadow_vs_size.ipynb (ce` | archive ref | `ARCHIVE_DIR / "exp2b_factorial" / "full" / "clips" if ARCHIVE_DIR else None,` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/02_exp2_shadow_vs_size.ipynb (ce` | archive ref | `ARCHIVE_DIR / "exp2b_factorial" / "full" / "stim" if ARCHIVE_DIR else None,` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/02_exp2_shadow_vs_size.ipynb (ce` | archive ref | `ARCHIVE_DIR / "exp2b_factorial" / "full" if ARCHIVE_DIR else None,` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/03_exp3_moving_light.ipynb (cell` | archive ref | `str(REPO_ROOT.parent / "blender_cvpr_upgrade"),` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/03_exp3_moving_light.ipynb (cell` | archive ref | `if EXP3_STIM_PURE is None and ARCHIVE_DIR and (ARCHIVE_DIR / "exp3_cycles_moving_light" / ` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/03_exp3_moving_light.ipynb (cell` | archive ref | `EXP3_STIM_PURE = ARCHIVE_DIR / "exp3_cycles_moving_light" / "stim_pure"` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/03_exp3_moving_light.ipynb (cell` | archive ref | `if EXP3_STIM_ORBIT is None and ARCHIVE_DIR and (ARCHIVE_DIR / "exp3_cycles_moving_light" /` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/03_exp3_moving_light.ipynb (cell` | archive ref | `EXP3_STIM_ORBIT = ARCHIVE_DIR / "exp3_cycles_moving_light" / "stim"` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/03_exp3_moving_light.ipynb (cell` | archive ref | `ARCHIVE_DIR / "exp3_cycles_moving_light" / "outputs_pure",` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/03_exp3_moving_light.ipynb (cell` | archive ref | `ARCHIVE_DIR / "fixes_abc" / "fixC_exp3_pure_refs",` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/03_exp3_moving_light.ipynb (cell` | archive ref | `ARCHIVE_DIR / "exp3_cycles_moving_light" / "outputs",` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/03_exp3_moving_light.ipynb (cell` | archive ref | `ARCHIVE_DIR / "fixes_abc" / "fixC_exp3_refs",` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/04_exp4_light_from_above.ipynb (` | archive ref | `str(REPO_ROOT.parent / "blender_cvpr_upgrade"),` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/04_exp4_light_from_above.ipynb (` | archive ref | `ARCHIVE_DIR / "exp4b_relief" / "core_stim" if ARCHIVE_DIR else None,` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/04_exp4_light_from_above.ipynb (` | archive ref | `ARCHIVE_DIR / "exp4b_relief" / "full_meas" if ARCHIVE_DIR else None,` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/04_exp4_light_from_above.ipynb (` | archive ref | `ARCHIVE_DIR / "exp4b_relief" / "sphere_validity" if ARCHIVE_DIR else None,` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/04_exp4_light_from_above.ipynb (` | archive ref | `if ARCHIVE_DIR and (ARCHIVE_DIR / "exp4b_relief" / "results.json").exists():` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/04_exp4_light_from_above.ipynb (` | archive ref | `EXP4_ARCH_RESULTS = ARCHIVE_DIR / "exp4b_relief" / "results.json"` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/04_exp4_light_from_above.ipynb (` | archive ref | `# Exact Ramachandran disc compositor (matching configs/exp4.yaml and a4_rotation_fix_lib)` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/05_exp5_corridors.ipynb (cell 1 ` | archive ref | `str(REPO_ROOT.parent / "blender_cvpr_upgrade"),` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/05_exp5_corridors.ipynb (cell 1 ` | archive ref | `ARCHIVE_DIR / "exp5_cycles_emmert" / "stim" if ARCHIVE_DIR else None,` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/05_exp5_corridors.ipynb (cell 1 ` | archive ref | `EXP5_ARCH_C3 = (ARCHIVE_DIR / "exp5_cycles_emmert" / "results_cycles_exp5.json") if (ARCHI` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/05_exp5_corridors.ipynb (cell 1 ` | archive ref | `EXP5_ARCH_FB5 = (ARCHIVE_DIR / "fixes_abc" / "fixB_exp5_results.json") if (ARCHIVE_DIR and` | Read-only archive path inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): notebooks/explain/README.md (L24)` | Archive paths (blender_cvpr_upgrade) | `blender_cvpr_upgrade` | Read-only archive folder/script names inside blender_cvpr_upgrade/ |
| `shade-depth (cv8508-perceptual-priors): survey/ANALYSIS_PLAN_V4.md` | entire file | `Old Exp 4 / Exp 5 references` | Locked preregistration (add dated addendum ANALYSIS_PLAN_V4_ADDENDUM_NUMBERING.md instead) |
| `paper (CV-8505-Project-Paper): sec/4_experiments.tex (L9)` | Lighting codes S1..L | `S1` | Exp 1 lighting condition codes |
| `paper (CV-8505-Project-Paper): sec/4_experiments.tex (L98)` | Camera names Cam A/B | `Cam A` | Exp 3b camera view labels Cam A / Cam B |
| `paper (CV-8505-Project-Paper): sec/X_suppl.tex (L175)` | World codes E1..E4 | `E1` | Exp 5 world codes E1 to E4 (Kersten room, open lawn, open wood planks, granite cobblestone |
| `website (CV8505-Project-Results + /gallery): README.md (L17)` | Survey Part 1 / Part 2 | `Part 1` | Human survey Part 1 (pairs with New Exp 2) / Part 2 (pairs with New Exp 3) |
| `website (CV8505-Project-Results + /gallery): data/exp1_cast_shadow_lighting.json (L3)` | Hypotheses H1..H3 | `H1` | Hypothesis labels H1 to H3 |
| `website (CV8505-Project-Results + /gallery): data/exp2_shadow_vs_size_factorial.json (L36)` | World codes E1..E4 | `E1` | Exp 5 world codes E1 to E4 (Kersten room, open lawn, open wood planks, granite cobblestone |
| `website (CV8505-Project-Results + /gallery): data/exp4_rotation_and_footprints.json (L126)` | Camera names Cam A/B | `camB_crop` | Exp 3b camera view labels Cam A / Cam B |
| `website (CV8505-Project-Results + /gallery): data/results.js (L1)` | Lighting codes S1..L | `S1` | Exp 1 lighting condition codes |
| `website (CV8505-Project-Results + /gallery): gallery/index.html (L883)` | Layout IDs L00.. | `L00` | Stimulus layout IDs |
| `website (CV8505-Project-Results + /gallery): index.html (L866)` | Locked survey version string | `cycles-size-task-v4` | Locked survey JSON version field for saved responses compatibility |
| `survey (cv8508-size-task): ANALYSIS_PLAN_V4.md` | entire file | `Old Exp 4 / Exp 5 references` | Locked preregistration (add dated addendum ANALYSIS_PLAN_V4_ADDENDUM_NUMBERING.md instead) |
| `survey (cv8508-size-task): debrief_v4.js (L148)` | Survey Part 1 / Part 2 | `Part 2` | Human survey Part 1 (pairs with New Exp 2) / Part 2 (pairs with New Exp 3) |
| `survey (cv8508-size-task): debrief_v4.js (L150)` | Camera names Cam A/B | `Cam A` | Exp 3b camera view labels Cam A / Cam B |
| `survey (cv8508-size-task): design_v4.js (L1)` | Locked survey version string | `cycles-size-task-v4.1` | Locked survey JSON version field for saved responses compatibility |
| `packaged_dataset (shade_dataset_release): README.md (L29)` | Camera names Cam A/B | `Cam A` | Exp 3b camera view labels Cam A / Cam B |
| `git history` (all 4 repos) | prior commit messages and tags | `pre-renumber` | Historical record stays unchanged; new CHANGELOG entry documents renumbering |
| `blender_cvpr_upgrade/` | entire archive directory | `exp1b_lighting`, `exp2b_factorial`, `exp3_cycles_moving_light`, `exp4b_relief`, `exp5_cycles_emmert`, `exp5_cycles_human_survey_v4` | Read-only archive; all repo archive fallback paths stay pointing to real archive names |
