"""Run fresh SHADE inference directly from the public Hugging Face releases."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.hf_stimuli import COUNTS, HASHES, fetch, validate
from src.models.registry import MODEL_SPECS, list_models, load_model

EXPS = tuple(k for k in COUNTS if k != "sweep")
ROTATION = {"da2_small_rotft": "da2_small_10k", "da2_base_rotft": "da2_base_6k",
            "da2_large_rotft": "da2_large_4.5k"}
VDA = {"vda_small": ("vits", "256875362cff76724b920335dfb4b29dd611f66e"),
       "vda_large": ("vitl", "7aafbcb5c6af0bac741aad2b6471894fb4761afa")}
STOCHASTIC = {"depthcrafter", "marigold", "marigold_normals", "lotus_normals"}


def checkpoint(key):
    from huggingface_hub import hf_hub_download
    if key in ROTATION:
        name = f"footprint_checkpoints/{ROTATION[key]}/{key}_fp16.pt"
        return hf_hub_download("iabhishekbasu/SHADE-rotation-ft", name,
                               revision="0468887e2ece7b74e665bccd9b79fbb0003a57fe")
    if key in VDA:
        enc, rev = VDA[key]
        return hf_hub_download(MODEL_SPECS[key].checkpoint_id,
                               f"video_depth_anything_{enc}.pth", revision=rev)
    return None


def rgb(path):
    with Image.open(path) as im:
        return im.convert("RGB")


def clip_frames(name, paths):
    frames = [rgb(p) for p in paths]
    if name.endswith("/mirror"):
        return [im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) for im in frames]
    # Exp 5 zero-shadow condition: use the empty plate outside the ball.
    rel = Path(name)
    if rel.name.startswith("v0.0_"):
        stim = paths[0].parents[4] / "stim" / rel.parent
        meta = json.loads((stim / "meta.json").read_text())
        clip = next(c for c in meta["clips"] if c["rel_dir"] == name)
        plate = np.asarray(rgb(stim / "plate.png"))
        with np.load(stim / "masks.npz") as masks:
            mask = masks[f"ball_cov_lam_{clip['lam']:+.2f}"] > 0
        if clip["mirror"]:
            plate, mask = plate[:, ::-1], mask[:, :, ::-1]
        frames = [Image.fromarray(np.where(mask[t, ..., None], np.asarray(im), plate))
                  for t, im in enumerate(frames)]
    return frames


def predict(wrapper, group, seed, clip, corridor_zoe=False):
    _, paths, fx, rotations = group
    if clip:
        frames = clip_frames(group[0], paths)
        if wrapper.spec.is_video:
            pred = wrapper.predict_clip([np.asarray(im) for im in frames], seed=seed)
        else:
            pred = np.stack([wrapper.predict(im, seed=seed, fx_px=fx) for im in frames])
        if len(pred) != len(paths):
            raise ValueError("Incomplete video prediction")
        return {"preds": np.asarray(pred, dtype=np.float32)}
    infer = wrapper.predict_corridor if corridor_zoe else wrapper.predict
    arrays = {}
    for path in paths:
        image = rgb(path)
        for angle in rotations:
            label = path.stem if len(rotations) == 1 else f"{path.stem}__rot{angle:03d}"
            raw = infer(image.rotate(-angle), seed=seed, fx_px=fx)
            arrays[label] = np.asarray(raw, dtype=np.float32)
    return arrays


def save_group(dest, arrays):
    dest.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        path = Path(tmp) / "pred.npz"
        np.savez_compressed(path, **arrays)
        path.replace(dest)


def run(wrapper, key, items, out, seed, resume, rendered=False):
    clip = key in ("exp4", "exp5")
    out.mkdir(parents=True, exist_ok=True)
    corridor_zoe = key == "exp2" and wrapper.spec.key == "zoedepth"
    # Recompute the eight corridor images even on resume to avoid stale postprocessing.
    total = 0
    if key == "exp4" and wrapper.spec.is_video:
        # A repeated first frame isolates the video model's own temporal drift.
        controls = [(name.replace("/light_ref/", "/static/"), [paths[0]] * 16, fx, rots)
                    for name, paths, fx, rots in items if "/light_ref/" in name]
        items = list(items) + controls
    for i, group in enumerate(items, 1):
        name, paths, _, rotations = group
        dest = out / (name + ".npz")
        if not (resume and not corridor_zoe and dest.is_file() and dest.stat().st_size):
            save_group(dest, predict(wrapper, group, seed, clip, corridor_zoe))
        total += len(paths) * len(rotations)
        if i % 50 == 0:
            print(f"{out.name}: {i}/{len(items)} groups", flush=True)
    if not total:
        raise ValueError(f"No predictions requested for {key}")
    info = dict(wrapper.metadata(), seed=seed, n_frames=total, archive_sha256=None if rendered else HASHES[key],
                input_source="local render" if rendered else "pinned archive")
    if key == "exp2":
        # Also export the paired format consumed by analyze_exp2.py.
        pairs = {}
        for name, *_ in items:
            with np.load(out / (name + ".npz")) as room:
                for state in ("noshadow", "shadow"):
                    pairs[f"{name}__{state}"] = room[f"sphere_{state}"]
        save_group(out / "corridors.npz", pairs)
    if key == "exp3":
        from src.measure.exp3_metrics import generate_lambertian_spheres, evaluate_sphere_sanity_check
        images, records = generate_lambertian_spheres(angles=tuple(range(0, 360, 15)), reps=2, seed=1234)
        preds = [wrapper.predict(im, seed=seed, fx_px=None) for im in images]
        info["sphere_validity"] = evaluate_sphere_sanity_check(
            preds, records, wrapper.spec.key, wrapper.raw_output_type)
    (out / "infer_meta.json").write_text(json.dumps(info, indent=2))
    print(f"{out}: {total} predictions", flush=True)


def check_dependencies(keys):
    from importlib.util import find_spec
    import os
    packages = {"moge2": "moge", "moge2_normal": "moge", "da3_large": "depth_anything_3",
                "da3mono_large": "depth_anything_3"}
    repos = {"vda_small": ("Video-Depth-Anything", "video_depth_anything"),
             "vda_large": ("Video-Depth-Anything", "video_depth_anything"),
             "lotus_normals": ("Lotus", "pipeline"),
             "depthcrafter": ("DepthCrafter", "depthcrafter")}
    missing = {v for k, v in packages.items() if k in keys and find_spec(v) is None}
    base = os.getenv("MODEL_REPOS_DIR")
    for k, (repo, package) in repos.items():
        if k in keys and find_spec(package) is None and not (base and (Path(base) / repo).is_dir()):
            missing.add(repo)
    if missing:
        raise SystemExit("Install external model code first (see README): " + ", ".join(sorted(missing)))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--experiments", nargs="+", choices=EXPS, default=list(EXPS))
    p.add_argument("--models", nargs="+", choices=list_models(), help="Default: all eligible models")
    p.add_argument("--data-dir", type=Path, default=ROOT / "data/hf-stimuli")
    p.add_argument("--out-dir", type=Path, default=ROOT / "outputs/hf")
    p.add_argument("--device", choices=("auto", "cuda", "cpu"), default="auto")
    p.add_argument("--rendered", action="store_true", help="Use local rendered folders under --data-dir, without fetching stimuli")
    p.add_argument("--smoke", action="store_true", help="Allow a single locally rendered scene for integration tests")
    p.add_argument("--core-only", action="store_true", help="Omit the extra Exp 3 lighting sweep")
    p.add_argument("--resume", action="store_true", help="Reuse groups written by a previous identical run")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--download-only", action="store_true")
    mode.add_argument("--plan", action="store_true", help="Show model and input counts without network access")
    args = p.parse_args()
    if args.smoke and not args.rendered:
        p.error("--smoke requires --rendered")
    wanted = set(args.models or list_models())
    plan = {}
    for exp in dict.fromkeys(args.experiments):
        keys = [k for k in list_models(exp) if k in wanted]
        if keys:
            plan[exp] = keys
    unused = wanted.difference(*(set(keys) for keys in plan.values()))
    if not plan or (args.models and unused):
        p.error(f"Models outside selected experiments: {sorted(unused)}")
    if not (args.plan or args.download_only):
        check_dependencies(set().union(*plan.values()))
    for exp, keys in plan.items():
        bundles = [exp] + (["sweep"] if exp == "exp3" and not args.core_only else [])
        print(f"{exp}: {len(keys)} models, {sum(COUNTS[b] for b in bundles)} inputs per seed: "
              + ", ".join(keys), flush=True)
        if args.plan:
            continue
        inputs = {}
        for b in bundles:
            root = args.data_dir / b if args.rendered else fetch(args.data_dir, b)
            inputs[b] = validate(root, b, smoke=args.smoke)
        if args.download_only:
            continue
        import torch
        device = ("cuda" if torch.cuda.is_available() else "cpu") if args.device == "auto" else args.device
        for model in keys:
            print(f"Loading {model} on {device}", flush=True)
            wrapper = load_model(model, device=device, weights_path=checkpoint(model))
            if model.startswith("da3"):
                wrapper.process_res = 504
            if model.startswith("marigold"):
                wrapper.inference_steps = 4
            for seed in (range(3) if model in STOCHASTIC else (0,)):
                tag = f"{model}_s{seed}" if model in STOCHASTIC else model
                for b, items in inputs.items():
                    out = args.out_dir / exp / b / tag if b == "sweep" else args.out_dir / exp / tag
                    run(wrapper, b, items, out, seed, args.resume, args.rendered)
            del wrapper
            if torch.cuda.is_available():
                torch.cuda.empty_cache()


if __name__ == "__main__":
    main()
