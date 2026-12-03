# Model Roster (21 Checkpoints)

Every model evaluated across Experiments 1 to 5 in CV8508, with its exact checkpoint identifier, family, parameter count, native raw output type, conversion to analyzed quantity, and experiment coverage. All entries match `results/models_21_roster.json` and `docs/FINAL_RESULTS.md`.

| # | Key | Display Label | Family | Exact Checkpoint ID | Params | Raw Output Type | Conversion to Analyzed Quantity | Experiments |
|---:|---|---|---|---|---|---|---|---|
| 1 | `da2_small` | DA-V2-Small | Relative | `depth-anything/Depth-Anything-V2-Small-hf` | 24.8M | `disparity` (higher = closer) | 2-pass affine fit to `1 / Z` in disparity space on background pixels, then invert to `Z` | Exp 1, Exp 2, Exp 3, Exp 4 |
| 2 | `da2_base` | DA-V2-Base | Relative | `depth-anything/Depth-Anything-V2-Base-hf` | 97.5M | `disparity` (higher = closer) | 2-pass affine fit to `1 / Z` in disparity space on background pixels, then invert to `Z` | Exp 1, Exp 2, Exp 3, Exp 4 |
| 3 | `da2_large` | DA-V2-Large | Relative | `depth-anything/Depth-Anything-V2-Large-hf` | 335.3M | `disparity` (higher = closer) | 2-pass affine fit to `1 / Z` in disparity space on background pixels, then invert to `Z` | Exp 1, Exp 2, Exp 3, Exp 4 |
| 4 | `da3_large` | DA3-Large | Relative | `depth-anything/DA3-LARGE` | 410.9M (351.6M depth) | `depth` (higher = farther, relative) | Affine-align to GT `Z` (`a * z + b`) on background pixels (including Exp 5 corridors) | Exp 1, Exp 2, Exp 3, Exp 4, Exp 5 |
| 5 | `da3mono_large` | DA3-Mono-Large | Relative | `depth-anything/DA3MONO-LARGE` | 334.2M | `depth` (higher = farther, relative) | Affine-align to GT `Z` (`a * z + b`) on background pixels (including Exp 5 corridors) | Exp 1, Exp 2, Exp 3, Exp 4, Exp 5 |
| 6 | `dpt_large` | DPT-Large | Relative | `Intel/dpt-large` | 343M | `disparity` (higher = closer) | 2-pass affine fit to `1 / Z` in disparity space on background pixels, then invert to `Z` | Exp 1, Exp 2, Exp 3, Exp 4 (footprints) |
| 7 | `depthpro` | Depth Pro | Metric | `apple/DepthPro-hf` | 952M | `metric_depth` (metres) | Direct metres (no GT alignment in primary metrics) | Exp 1, Exp 2, Exp 3, Exp 4 (footprints), Exp 5 |
| 8 | `moge2` | MoGe-2 | Metric | `Ruicheng/moge-2-vitl` | 331M | `metric_depth` (metres) | Direct metres (no GT alignment in primary metrics) | Exp 1, Exp 2, Exp 3, Exp 4 (footprints), Exp 5 |
| 9 | `metric3d_vitl` | Metric3D v2 | Metric | `JUGGHM/Metric3D/metric_depth_vit_large_800k.pth` | 304M | `metric_depth` (metres) | Canonical-focal rescaling using exact Blender `fx_px` to metres | Exp 1, Exp 2, Exp 3, Exp 4 (footprints), Exp 5 |
| 10 | `zoedepth` | ZoeDepth | Metric | `Intel/zoedepth-nyu-kitti` | 345M | `metric_depth` (metres) | Direct metres (no GT alignment in primary metrics) | Exp 1, Exp 2, Exp 3, Exp 4 (footprints), Exp 5 |
| 11 | `marigold` | Marigold (ens=10) | Diffusion | `prs-eth/marigold-depth-v1-1` | 865.9M UNet (~1.3B full, 3 seeds) | `affine_depth` (0..1, higher = farther) | Affine-align to GT `Z` (`a * z + b`), averaged across 3 seeds | Exp 1, Exp 2, Exp 3, Exp 4 (footprints) |
| 12 | `vda_small` | VDA-Small | Video | `depth-anything/Video-Depth-Anything-Small` | 28.4M | `disparity` (higher = closer, 16-frame clip) | Invert and clip-global affine-align to GT `Z` | Exp 2, Exp 3 |
| 13 | `vda_large` | VDA-Large | Video | `depth-anything/Video-Depth-Anything-Large` | 381.8M | `disparity` (higher = closer, 16-frame clip) | Invert and clip-global affine-align to GT `Z` | Exp 2, Exp 3 |
| 14 | `depthcrafter` | DepthCrafter | Video Diffusion | `tencent/DepthCrafter` + `stabilityai/stable-video-diffusion-img2vid-xt` | ~1.5B (3 seeds) | `disparity` (higher = closer, 16-frame clip) | Invert and clip-global affine-align to GT `Z`, averaged across 3 seeds | Exp 2, Exp 3 |
| 15 | `dsine` | DSINE | Normal | `hugoycj/DSINE-hub:DSINE` | 72M | `normal` (unit 3-vector in camera coords) | Ring-subtracted outward radial surface tilt (`n_r`) | Exp 4 |
| 16 | `moge2_normal` | MoGe-2 Normals | Normal | `Ruicheng/moge-2-vitl-normal` | 331M | `normal` (unit 3-vector in camera coords) | Ring-subtracted outward radial surface tilt (`n_r`) | Exp 4 |
| 17 | `marigold_normals` | Marigold Normals | Diffusion Normal | `prs-eth/marigold-normals-v1-1` | ~1.3B (3 seeds) | `normal` (unit 3-vector in camera coords) | Ring-subtracted outward radial surface tilt (`n_r`), averaged across 3 seeds | Exp 4 (footprints) |
| 18 | `lotus_normals` | Lotus Normals | Diffusion Normal | `jingheya/lotus-normal-g-v1-1` | ~1.3B (3 seeds) | `normal` (unit 3-vector in camera coords) | Ring-subtracted outward radial surface tilt (`n_r`), averaged across 3 seeds | Exp 4 (footprints) |
| 19 | `da2_small_rotft` | DA-V2-S (RotFT) | Fine-tuned | `depth-anything/Depth-Anything-V2-Small-hf` + rotation fine-tune | 24.8M | `disparity` (higher = closer) | Same as `da2_small` | Exp 4 |
| 20 | `da2_base_rotft` | DA-V2-B (RotFT) | Fine-tuned | `depth-anything/Depth-Anything-V2-Base-hf` + rotation fine-tune | 97.5M | `disparity` (higher = closer) | Same as `da2_base` | Exp 4 |
| 21 | `da2_large_rotft` | DA-V2-L (RotFT) | Fine-tuned | `depth-anything/Depth-Anything-V2-Large-hf` + rotation fine-tune | 335.3M | `disparity` (higher = closer) | Same as `da2_large` | Exp 4 |
