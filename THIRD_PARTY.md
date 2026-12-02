# Third-Party Licenses & Asset Provenance

This repository contains **zero redistributed third-party model weights, zero redistributed SUN397 photographs, and zero third-party textures, HDRIs, or 3D meshes**.

- **Original code in this repository:** MIT License (`LICENSE`).
- **Original results, tables, docs, and procedural stimulus definitions:** CC-BY-4.0 (`LICENSE-DATA`).
- **Blender 4.3 (`bpy`) procedural rendering:** All synthetic stimuli across Experiments 1, 2, 3, 4 (footprints and craters), and 5 are generated 100% procedurally inside Blender 4.3 Cycles using built-in Cycles shader nodes (procedural wood, stone, concrete, terrazzo, tile, plaster, grass, sand, mud, snow, and parametric surface meshes). Blender 4.3 is an external rendering engine licensed under **GPL-3.0-or-later** (`https://www.blender.org/about/license/`).

---

## 1. Evaluated Foundation Model Checkpoints (21 Checkpoints)

All weights are downloaded directly from their official upstream HuggingFace or GitHub repositories via `scripts/download_models.py` under their respective upstream licenses:

| # | Model Name | Upstream Checkpoint / Repository | Upstream License | Notes |
|---:|---|---|---|---|
| 1 | DA-V2-Small | `depth-anything/Depth-Anything-V2-Small-hf` | Apache-2.0 | HuggingFace |
| 2 | DA-V2-Base | `depth-anything/Depth-Anything-V2-Base-hf` | CC-BY-NC-4.0 | Non-commercial research |
| 3 | DA-V2-Large | `depth-anything/Depth-Anything-V2-Large-hf` | CC-BY-NC-4.0 | Non-commercial research |
| 4 | DA3-Large | `depth-anything/DA3-LARGE` | CC-BY-NC-4.0 | Non-commercial research |
| 5 | DA3-Mono-Large | `depth-anything/DA3MONO-LARGE` | Apache-2.0 | HuggingFace |
| 6 | DPT-Large | `Intel/dpt-large` | Apache-2.0 | HuggingFace |
| 7 | Depth Pro | `apple/DepthPro-hf` | Apple Machine Learning Research Model License (AMLR) | Research license |
| 8 | MoGe-2 | `Ruicheng/moge-2-vitl` | MIT | HuggingFace / GitHub |
| 9 | Metric3D v2 | `JUGGHM/Metric3D/metric_depth_vit_large_800k.pth` | BSD-2-Clause | GitHub / HuggingFace |
| 10 | ZoeDepth | `Intel/zoedepth-nyu-kitti` | MIT | HuggingFace / GitHub |
| 11 | Marigold (`ens=10`) | `prs-eth/marigold-depth-v1-1` | CreativeML Open RAIL++-M | HuggingFace |
| 12 | VDA-Small | `depth-anything/Video-Depth-Anything-Small` | Apache-2.0 | HuggingFace |
| 13 | VDA-Large | `depth-anything/Video-Depth-Anything-Large` | CC-BY-NC-4.0 | Non-commercial research |
| 14 | DepthCrafter | `tencent/DepthCrafter` + `stabilityai/stable-video-diffusion-img2vid-xt` | Tencent Non-Commercial Research License + Stability AI Community License | Non-commercial research |
| 15 | DSINE | `hugoycj/DSINE-hub:DSINE` | Imperial College London Non-Commercial Research License | Non-commercial research |
| 16 | MoGe-2 Normals | `Ruicheng/moge-2-vitl-normal` | MIT | HuggingFace / GitHub |
| 17 | Marigold Normals | `prs-eth/marigold-normals-v1-1` | CreativeML Open RAIL++-M | HuggingFace |
| 18 | Lotus Normals | `jingheya/lotus-normal-g-v1-1` | Apache-2.0 | HuggingFace |
| 19 | DA-V2-S (RotFT) | Fine-tuned from `depth-anything/Depth-Anything-V2-Small-hf` | Apache-2.0 | Derived from #1 |
| 20 | DA-V2-B (RotFT) | Fine-tuned from `depth-anything/Depth-Anything-V2-Base-hf` | CC-BY-NC-4.0 | Derived from #2 |
| 21 | DA-V2-L (RotFT) | Fine-tuned from `depth-anything/Depth-Anything-V2-Large-hf` | CC-BY-NC-4.0 | Derived from #3 |

---

## 2. External Dataset (Experiment 4 Real Photographs)

- **SUN397** (Xiao et al., CVPR 2010; accessed via `tanganke/sun397` Parquet mirror on HuggingFace): Academic / non-commercial research use only (`https://vision.princeton.edu/projects/2010/SUN/`).
- No SUN397 images are included in this repository. Only the lightweight index manifest `configs/sun397_test_manifest.json` (30 test shard/row indices) and the deterministic split script `scripts/download_sun397.py` (train shards `2, 5, 8, 11, 14, 17`, `np.random.default_rng(42).permutation(6541)` into `6,141` train + `400` val) are provided.
