# SHADE Teaching Notebooks (`notebooks/explain/`)

Six executed, self-contained teaching notebooks walking through every SHADE experiment from input pixels to final statistical verdict, ordered by hypothesis (**H1**: Experiments 1 and 2; **H2**: Experiments 3 and 4; **H3**: Experiment 5).

## Notebooks and Static HTML Exports

| File | Static HTML | Hypothesis | Topic |
|---|---|---|---|
| [00_index.ipynb](00_index.ipynb) | [html/00_index.html](html/00_index.html) | Overview | Index, hypotheses, run instructions, glossary, live final JSON check |
| [01_exp1_cast_shadows.ipynb](01_exp1_cast_shadows.ipynb) | [html/01_exp1_cast_shadows.html](html/01_exp1_cast_shadows.html) | H1 | Cast shadows across 12 rooms and 9 natural lighting conditions (2,700 posed + 60 BG) |
| [02_exp2_corridors.ipynb](02_exp2_corridors.ipynb) | [html/02_exp2_corridors.html](html/02_exp2_corridors.html) | H1 | Calibrated 4 corridors (`shadow off` vs `shadow on`, Brunswik and Thouless ratios, human study Part 1) |
| [03_exp3_light_from_above.ipynb](03_exp3_light_from_above.ipynb) | [html/03_exp3_light_from_above.html](html/03_exp3_light_from_above.html) | H2 | Light from above on 40 3D footprints/craters (24-dir bump share, upright angled front-vs-back, ordinary SUN397 rotation FT, human study Part 2) |
| [04_exp4_moving_light.ipynb](04_exp4_moving_light.ipynb) | [html/04_exp4_moving_light.html](html/04_exp4_moving_light.html) | H2 | Moving light vs stationary ball (orbiting sun + 3 poles, signed % of G with 95% CI, video vs single-frame) |
| [05_exp5_shadow_vs_size.ipynb](05_exp5_shadow_vs_size.ipynb) | [html/05_exp5_shadow_vs_size.html](html/05_exp5_shadow_vs_size.html) | H3 | Shadow-vs-size 2x2 factorial inside 4x5 grid across 4 worlds (52 layouts) |

## Design Rules Followed by Every Notebook

- **Runs top-to-bottom on CPU** (no Blender, no GPU, under 1 minute per notebook on a standard laptop CPU).
- **Real repository code only**: imports `src/measure/alignment.py`, `src/measure/exp1_metrics.py` through `src/measure/exp5_metrics.py`, `src/stats/bootstrap.py`, and `src/models/registry.py`.
- **One live CPU model (`da2_small`)** runs directly on demo stimuli inside every experiment notebook; full multi-model tables are recomputed from saved per-unit measurements and checked against `results/*_final.json`.
- **No SUN397 redistribution**: Experiment 3 keeps `SHADE_SHOW_SUN397` disabled by default and embeds zero SUN397 pixels in committed `.ipynb` or HTML files.
- **Executed outputs committed**: all six `.ipynb` files are committed with full outputs and exported to static HTML in `notebooks/explain/html/`.

## Running Headlessly

```bash
export SHADE_DATA_DIR=/path/to/shade_eval_data
for nb in notebooks/explain/0*.ipynb; do
  jupyter nbconvert --to notebook --execute --inplace "$nb"
  jupyter nbconvert --to html --output-dir notebooks/explain/html "$nb"
done
```
