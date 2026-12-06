# Fresh inference on the released SHADE stimuli

Run commands from the repository root with the full environment in [environment.yml](../environment.yml). Install PyTorch for your specific GPU. A small CPU run with DA-V2-Small is enough to check the data path. The full run needs a suitable GPU, third-party model code and considerable storage.

## Choose what to run

```bash
python scripts/infer_hf.py --plan
python scripts/infer_hf.py --experiments exp2 --models da2_small
python scripts/infer_hf.py --experiments exp3 --core-only --download-only
```

Only the first command is a preview. Experiment and model lists are space separated. The default runs each eligible model, including diffusion seeds 0, 1 and 2. A selected model runs only on applicable experiments. The runner rejects a model that applies to none of the requested experiments.

| Experiment | Models | Released inputs per model and seed |
| --- | ---: | --- |
| 1 | 11 | 12 rooms × 225 posed images. Empty backgrounds are excluded. |
| 2 | 11 | Four matched corridors with shadows off and on. |
| 3 | 18 | 480 core and crop views after rotation, 48 generated sphere checks, plus 23,040 rotated lighting-sweep inputs. `--core-only` skips the sweep. |
| 4 | 14 | 24 layouts × 3 clips × 16 frames × original and mirrored views. |
| 5 | 14 | 52 layouts × 42 clips × 16 frames, including mirrored clips and real-motion calibration. For zero-shadow clips the runner restores the empty floor outside the ball mask. |

The [five stimulus archives](https://huggingface.co/datasets/iabhishekbasu/SHADE) total about 9.49 GB compressed. The runner also selects **only** the [synthetic lighting sweep](https://huggingface.co/datasets/iabhishekbasu/SHADE-raw-preds/tree/main/shards/exp3_raw_renders) (1.37 GB) from the larger archive. It never downloads the raw prediction shards. The footprint transfer test uses models saved after 10,000 steps for Small, 6,000 for Base and 4,500 for Large. The separate SUN397 comparison uses 10,000 steps and three seeds per size. Unequal training durations limit conclusions about the effect of model size on footprints. The three [footprint checkpoints](https://huggingface.co/iabhishekbasu/SHADE-rotation-ft/tree/main/footprint_checkpoints) are separate from the equal-step SUN397 training runs. Inference uses the released checkpoint for each size. SUN397 photographs and retraining are unnecessary here.

## Set up the full roster

The base environment covers the Transformers models. For the remaining models, follow the upstream dependency instructions for [DA3](https://github.com/ByteDance-Seed/Depth-Anything-3), [MoGe](https://github.com/microsoft/MoGe), [Video Depth Anything](https://github.com/DepthAnything/Video-Depth-Anything), [DepthCrafter](https://github.com/Tencent/DepthCrafter) and [Lotus](https://github.com/EnVision-Research/Lotus). The following commands set up the Python packages and source paths. Install any additional dependencies required by the selected upstream versions and GPU. Use separate environments and select individual models if upstream dependencies conflict.

```bash
python -m pip install git+https://github.com/microsoft/MoGe.git git+https://github.com/ByteDance-Seed/Depth-Anything-3.git
export MODEL_REPOS_DIR="$PWD/cache/model-repos"
mkdir -p "$MODEL_REPOS_DIR"
git clone https://github.com/DepthAnything/Video-Depth-Anything.git "$MODEL_REPOS_DIR/Video-Depth-Anything"
git clone https://github.com/Tencent/DepthCrafter.git "$MODEL_REPOS_DIR/DepthCrafter"
git clone https://github.com/EnVision-Research/Lotus.git "$MODEL_REPOS_DIR/Lotus"
```

The runner checks the external source paths before downloading stimuli. Keep `MODEL_REPOS_DIR` exported in each new shell. Model weights are fetched on first use. Metric3D and DSINE use PyTorch Hub, which runs upstream Python code. Review the upstream code and model licenses and authenticate with Hugging Face if an upstream checkpoint requires access. SHADE stimuli are public.

## Run and resume

```bash
python scripts/infer_hf.py --download-only
python scripts/infer_hf.py --device cuda --resume
```

The download step is optional. Set `HF_HOME` for the Hub cache and use `--data-dir` and `--out-dir` to put extracted inputs and predictions on scratch storage. Allow space for cached archives, extracted files, model weights and predictions. A single 512 × 384 float32 map takes 0.75 MiB before compression. Experiment 5 alone produces about 25.6 GiB per model and seed before compression. Use a fresh output directory when changing code or weights. With `--resume`, existing nonempty group files are trusted. New groups are written atomically.

## Read the outputs

The default output tree is `outputs/hf/<experiment>/<model-or-seed>/`. Experiment 3 has separate `exp3/sweep/<model-or-seed>/` outputs. Each completed run has `infer_meta.json` with the input digest, seed and number of model predictions. For single images the NPZ keys identify the input and, where relevant, the clockwise rotation. Each video archive has a `preds` array in frame order. Video models see the whole clip, while image models see individual frames. Experiment 2 also exports `corridors.npz` for the paired analysis command in the README.

This workflow generates native model outputs. Computing the published statistics from the released measurements is a separate [CPU workflow](../README.md#reproduce). For the new Blender layouts, use the same inference command with `--rendered --data-dir data/rendered`. The experiment runners use `scripts/measure_rendered.py` to convert these outputs for analysis. For previously generated predictions use a fresh measurements directory. Fresh predictions can vary with checkpoint versions, numeric precision and hardware.

### Experiment 4 controls and intrinsics

The 2,304 inputs count the three scene conditions and their mirrors. Video models also process 768 repeated-frame inputs (the first frame with poles, repeated 16 times in each orientation and layout). These estimate drift on a still image. The Cycles camera used 52 degrees. When metadata lacks camera intrinsics the evaluated CAMD inference script used a 50-degree fallback. This runner preserves that fallback for comparability. Only models that consume the focal length can be affected.
