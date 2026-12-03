# SHADE Teaching Notebooks (`notebooks/explain/`)

Six executable, plain-English teaching notebooks that walk step by step through every SHADE experiment in presentation order (**H1**: Exps 1 and 2; **H2**: Exps 3 and 4; **H3**: Exp 5) from raw rendered pixels to final statistical verdict, using the exact repository functions in `src/` and verifying all headline numbers against `results/*.json`.

## Files

- [00_index.ipynb](00_index.ipynb) ([HTML](html/00_index.html)): Overview, glossary, setup instructions, and links to all five experiments.
- [01_exp1_cast_shadows.ipynb](01_exp1_cast_shadows.ipynb) ([HTML](html/01_exp1_cast_shadows.html)): Experiment 1 (H1) cast-shadow depth pull, 10 lighting conditions, floor-bounce shading confound, and bright-patch control.
- [02_exp2_corridors.ipynb](02_exp2_corridors.ipynb) ([HTML](html/02_exp2_corridors.html)): Experiment 2 (H1) calibrated 3D corridors, Brunswik-style constancy ratio, 6-stage realism ladder, and matched human study (`Survey v4` Part 1).
- [03_exp3_light_from_above.ipynb](03_exp3_light_from_above.ipynb) ([HTML](html/03_exp3_light_from_above.html)): Experiment 3 (H2, `3a` and `3b`) shaded-disc cosine tuning across 24 light directions, rotated SUN397 photo phase shift (photo pixels gated off by default via `SHADE_SHOW_SUN397`), equal-step rotation fine-tuning, 3D reliefs (overhead view, angled view, cropped angled view), the 90% sphere check, and matched human study (`Survey v4` Part 2).
- [04_exp4_moving_light.ipynb](04_exp4_moving_light.ipynb) ([HTML](html/04_exp4_moving_light.html)): Experiment 4 (H2) moving light with stationary ball, signed `A / G` false-motion ratio, mirrored layouts, and video vs single-frame models.
- [05_exp5_shadow_vs_size.ipynb](05_exp5_shadow_vs_size.ipynb) ([HTML](html/05_exp5_shadow_vs_size.html)): Experiment 5 (H3) shadow-vs-size 2x2 factorial contrasts, normalization by real-motion gain `G`, and across-world Holm permutation test across the four worlds (Kersten room, open lawn, open wood planks, granite cobblestones).

## Reading Without Running

Every notebook is committed **with full executed outputs** and also exported to standalone HTML inside `notebooks/explain/html/`. Open any `.html` file in a browser to read all text, LaTeX equations, tables, and high-resolution figures without installing Python.

## Running Locally on a Laptop CPU (No GPU, No Blender)

Each notebook runs strictly on CPU (`CUDA_VISIBLE_DEVICES=""`), loads one small model (`da2_small`, 24.8M parameters) live for its demonstration subset, and reads saved per-unit measurements for all multi-model tables. Typical CPU runtimes are 15 to 90 seconds per notebook (well under 10 minutes).

### Data Setup

Point `SHADE_DATA_DIR` to an unpacked copy of the packaged SHADE dataset (`shade_eval_bundle_v1.tar.gz` plus the rendered stimulus subsets) or place it at `<repo_root>/data/`. If you have a local read-only copy of the working archive (`blender_cvpr_upgrade/`), you may instead set `SHADE_ARCHIVE_DIR=/path/to/blender_cvpr_upgrade` (or place it alongside the repo).

For Experiment 3's rotated photograph demo, **no SUN397 image pixels are redistributed or embedded in the committed notebooks or HTML**. Display of the rotated SUN397 photograph is gated behind `SHADE_SHOW_SUN397=1` (off by default); when off, the notebook displays a placeholder card and prints the per-rotation cosine-tuning numbers. If you reconstruct SUN397 locally via `scripts/download_sun397.py` and set `SHADE_SHOW_SUN397=1`, the notebook renders the rotated photograph locally.

### Headless Execution and HTML Export

```bash
export SHADE_DATA_DIR=/path/to/shade_data
for nb in notebooks/explain/0*.ipynb; do
  jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=600 "$nb"
  jupyter nbconvert --to html --output-dir notebooks/explain/html "$nb"
done
```
