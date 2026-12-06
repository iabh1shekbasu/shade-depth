#!/usr/bin/env python3
"""Run SHADE model inference on rendered stimuli for Experiments 1 to 5.

Loads checkpoints exclusively through ``src.models.registry`` and writes float32
compressed ``.npz`` predictions plus per-model metadata JSON compatible with
``scripts/analyze_exp1.py`` through ``scripts/analyze_exp2.py``.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import torch
from PIL import Image

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.config import load_config
from src.measure.exp3_metrics import evaluate_sphere_sanity_check, generate_lambertian_spheres
from src.models.registry import MODEL_SPECS, list_models, load_model

_STOCHASTIC_KEYS = {"marigold", "depthcrafter", "marigold_normals", "lotus_normals"}


def _resolve_device(device_arg: str) -> str:
    """Resolve ``auto`` to ``cuda`` when available, otherwise ``cpu``."""
    if device_arg == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    return device_arg


def _weights_for_model(key: str, weights_dir: Path | None) -> str | None:
    """Locate optional local weight file (e.g. RotFT or VDA .pth) inside ``weights_dir``."""
    if weights_dir is None:
        return None
    for ext in (".pt", ".pth", ".safetensors"):
        for stem in (key, f"{key}_fp16", f"{key}_s0_fp16", f"{key}_s0"):
            cand = weights_dir / f"{stem}{ext}"
            if cand.exists():
                return str(cand)
    return None


def _predict_single(wrapper: Any, img: Image.Image, seed: int, fx_px: float | None) -> np.ndarray:
    """Run a single-frame wrapper and return float32 native output."""
    return np.asarray(wrapper.predict(img, seed=seed, fx_px=fx_px), dtype=np.float32)


def _infer_exp1(wrapper: Any, stim_dir: Path, out_dir: Path, seed: int) -> int:
    """Run single-frame inference on Experiment 1 room renders (room subdirs or legacy flat dir)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    room_dirs = sorted(
        p for p in stim_dir.iterdir()
        if p.is_dir() and (p / "meta.json").exists() and (p / "masks.npz").exists()
    )
    if room_dirs:
        n_frames = 0
        for rdir in room_dirs:
            meta = json.loads((rdir / "meta.json").read_text(encoding="utf-8"))
            fx_px = meta.get("fx_px")
            arrays: dict[str, np.ndarray] = {}
            for png in sorted(rdir.glob("*.png")):
                if png.name.startswith("BG_"):
                    continue
                arrays[png.stem] = _predict_single(wrapper, Image.open(png).convert("RGB"), seed=seed, fx_px=fx_px)
                n_frames += 1
            if arrays:
                np.savez_compressed(out_dir / f"{rdir.name}.npz", **arrays)
        return n_frames

    metas = sorted(stim_dir.glob("*_meta.json"))
    by_room: dict[str, dict[str, np.ndarray]] = {}
    n_frames = 0
    for mp in metas:
        meta = json.loads(mp.read_text(encoding="utf-8"))
        stem = mp.name[: -len("_meta.json")]
        png = stim_dir / f"{stem}.png"
        if not png.exists():
            continue
        room_key = f"room{int(meta.get('room_idx', 0)):02d}"
        pred = _predict_single(wrapper, Image.open(png).convert("RGB"), seed=seed, fx_px=meta.get("fx_px"))
        by_room.setdefault(room_key, {})[stem] = pred
        n_frames += 1
    for room_key, arrays in by_room.items():
        np.savez_compressed(out_dir / f"{room_key}.npz", **arrays)
    return n_frames


def _infer_exp5(wrapper: Any, stim_dir: Path, out_dir: Path, seed: int) -> int:
    """Run single-frame or video-clip inference on all Experiment 5 factorial clips."""
    out_dir.mkdir(parents=True, exist_ok=True)
    clip_dirs = sorted(p for p in stim_dir.iterdir() if p.is_dir() and (p / "meta.json").exists())
    n_frames = 0
    for cdir in clip_dirs:
        meta = json.loads((cdir / "meta.json").read_text(encoding="utf-8"))
        frame_paths = sorted(cdir.glob("frame_*.png"))
        if not frame_paths:
            continue
        if wrapper.spec.is_video:
            frames_np = [np.asarray(Image.open(fp).convert("RGB")) for fp in frame_paths]
            preds = np.asarray(wrapper.predict_clip(frames_np, seed=seed), dtype=np.float32)
        else:
            preds = np.stack(
                [_predict_single(wrapper, Image.open(fp).convert("RGB"), seed=seed, fx_px=meta.get("fx_px")) for fp in frame_paths],
                axis=0,
            )
        np.savez_compressed(out_dir / f"{cdir.name}.npz", preds=preds)
        n_frames += len(frame_paths)
    return n_frames


def _infer_exp4(wrapper: Any, stim_dir: Path, out_dir: Path, seed: int) -> int:
    """Run single-frame or video-clip inference on Experiment 4 moving-light clips."""
    return _infer_exp5(wrapper, stim_dir, out_dir, seed=seed)


def _infer_exp3(wrapper: Any, stim_dir: Path, out_dir: Path, seed: int) -> int:
    """Run single-frame depth or normal inference on Experiment 3 reliefs (rot=0, rot=180, and crops)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    metas = sorted(stim_dir.glob("*_meta.json"))
    n_frames = 0
    by_scene: dict[str, dict[str, np.ndarray]] = {}
    for mp in metas:
        meta = json.loads(mp.read_text(encoding="utf-8"))
        stem = mp.name[: -len("_meta.json")]
        png = stim_dir / f"{stem}.png"
        if not png.exists():
            continue
        scene_id = f"{meta['material']}_{meta['shape']}_{meta['polarity']}"
        img0 = Image.open(png).convert("RGB")
        fx_px = meta.get("fx_px")
        by_scene.setdefault(scene_id, {})[f"{stem}__rot000"] = _predict_single(wrapper, img0, seed=seed, fx_px=fx_px)
        by_scene[scene_id][f"{stem}__rot180"] = _predict_single(wrapper, img0.rotate(180), seed=seed, fx_px=fx_px)
        n_frames += 2
        crop_png = stim_dir / f"{stem}_crop.png"
        if crop_png.exists():
            crop0 = Image.open(crop_png).convert("RGB")
            by_scene[scene_id][f"{stem}_crop__rot000"] = _predict_single(wrapper, crop0, seed=seed, fx_px=fx_px)
            by_scene[scene_id][f"{stem}_crop__rot180"] = _predict_single(wrapper, crop0.rotate(180), seed=seed, fx_px=fx_px)
            n_frames += 2
    for scene_id, arrays in by_scene.items():
        np.savez_compressed(out_dir / f"{scene_id}.npz", **arrays)
    return n_frames


def _infer_exp2(wrapper: Any, stim_dir: Path, out_dir: Path, seed: int) -> int:
    """Run single-frame inference on Experiment 2 calibrated corridor renders (flat or corridor subdirs)."""
    if (stim_dir / "corridors_stim").is_dir():
        stim_dir = stim_dir / "corridors_stim"
    out_dir.mkdir(parents=True, exist_ok=True)
    arrays: dict[str, np.ndarray] = {}
    subdirs = sorted(p for p in stim_dir.iterdir() if p.is_dir() and (p / "gt_and_masks.npz").exists())
    if subdirs:
        for sdir in subdirs:
            meta = json.loads((sdir / "meta.json").read_text(encoding="utf-8")) if (sdir / "meta.json").exists() else {}
            fx_px = meta.get("fx_px", 787.3166751664497)
            for tag, fname in (("noshadow", "sphere_noshadow.png"), ("shadow", "sphere_shadow.png")):
                png = sdir / fname
                if png.exists():
                    predict = wrapper.predict_corridor if wrapper.spec.key == "zoedepth" else wrapper.predict
                    with Image.open(png) as im:
                        arrays[f"{sdir.name}__{tag}"] = np.asarray(
                            predict(im.convert("RGB"), seed=seed, fx_px=fx_px), dtype=np.float32)
    else:
        for mp in sorted(stim_dir.glob("*_meta.json")):
            meta = json.loads(mp.read_text(encoding="utf-8"))
            stem = mp.name[: -len("_meta.json")]
            png = stim_dir / f"{stem}.png"
            if not png.exists():
                continue
            arrays[stem] = _predict_single(wrapper, Image.open(png).convert("RGB"), seed=seed, fx_px=meta.get("fx_px"))
    if arrays:
        np.savez_compressed(out_dir / "corridors.npz", **arrays)
    return len(arrays)


_INFER_DISPATCH = {
    "exp1": _infer_exp1,
    "exp2": _infer_exp2,
    "exp3": _infer_exp3,
    "exp4": _infer_exp4,
    "exp5": _infer_exp5,
}


def run_inference(
    exp: str,
    stim_dir: Path,
    out_root: Path,
    model_keys: list[str],
    device: str = "auto",
    seeds: list[int] | None = None,
    local_only: bool = False,
    weights_dir: Path | None = None,
    sphere_check: bool = False,
    sphere_angles: int = 24,
) -> dict[str, Any]:
    """Run registered models on rendered experiment stimuli and save predictions to ``out_root``."""
    dev = _resolve_device(device)
    seed_list = seeds or [0]
    out_root.mkdir(parents=True, exist_ok=True)
    summary: dict[str, Any] = {"experiment": exp, "device": dev, "runs": []}

    sphere_ims: list[Image.Image] = []
    sphere_recs: list[dict[str, Any]] = []
    if sphere_check:
        step = max(15, 360 // max(sphere_angles, 1))
        sphere_ims, sphere_recs = generate_lambertian_spheres(angles=tuple(range(0, 360, step)), reps=2, seed=1234)

    for key in model_keys:
        if key not in MODEL_SPECS:
            raise KeyError(f"Unknown model key '{key}'.")
        wpath = _weights_for_model(key, weights_dir)
        wrapper = load_model(key, device=dev, local_files_only=local_only, weights_path=wpath)
        if exp == "exp2" and key == "marigold":
            wrapper.inference_steps = 4
        if exp == "exp2" and key in ("da3_large", "da3mono_large"):
            wrapper.process_res = 504
        run_seeds = seed_list if key in _STOCHASTIC_KEYS else [seed_list[0]]
        for seed in run_seeds:
            tag = f"{key}_s{seed}" if key in _STOCHASTIC_KEYS else key
            model_out = out_root / tag
            t0 = time.time()
            n_frames = _INFER_DISPATCH[exp](wrapper, stim_dir, model_out, seed=seed)
            if not n_frames:
                raise ValueError("No compatible inputs. Use scripts/infer_hf.py --rendered for the new Exp 3–5 layouts.")
            dt = time.time() - t0
            meta = {
                **wrapper.metadata(),
                "tag": tag,
                "seed": seed,
                "n_frames": n_frames,
                "seconds": round(dt, 2),
                "gpu_hours": round(dt / 3600.0, 5),
            }
            (model_out / "infer_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
            if sphere_check and not wrapper.spec.is_video:
                s_preds = [_predict_single(wrapper, im, seed=seed, fx_px=None) for im in sphere_ims]
                s_res = evaluate_sphere_sanity_check(s_preds, sphere_recs, key, wrapper.raw_output_type)
                s_dir = out_root / "sphere_validity"
                s_dir.mkdir(parents=True, exist_ok=True)
                (s_dir / f"{tag}.json").write_text(json.dumps({**meta, **s_res}, indent=2), encoding="utf-8")
                meta["sphere_validity"] = s_res
            summary["runs"].append(meta)
            print(f"[INFER {exp}] {tag}: {n_frames} frame(s) in {dt:.1f}s -> {model_out}", flush=True)
        del wrapper
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    (out_root / "infer_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> None:
    """CLI entry point for SHADE model inference."""
    parser = argparse.ArgumentParser(description="Run SHADE model inference on rendered stimuli.")
    parser.add_argument("--exp", required=True, choices=["exp1", "exp2", "exp3", "exp4", "exp5"])
    parser.add_argument("--config", default=None, help="Optional YAML config (defaults to configs/<exp>.yaml).")
    parser.add_argument("--stim-dir", required=True, help="Directory of rendered stimuli from src/rendering/.")
    parser.add_argument("--out-dir", required=True, help="Output directory for per-model .npz predictions.")
    parser.add_argument("--models", default="all", help="'all' or comma-separated model keys from registry.")
    parser.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"])
    parser.add_argument("--seeds", default="0,1,2", help="Comma-separated seeds for stochastic diffusion models.")
    parser.add_argument("--local-only", action="store_true", help="Load cached Hugging Face checkpoints offline.")
    parser.add_argument("--weights-dir", default=None, help="Optional directory containing local .pt/.pth weights.")
    parser.add_argument("--sphere-check", action="store_true", help="Also run Exp 3 90% Lambertian sphere sanity check.")
    parser.add_argument("--sphere-angles", type=int, default=24, help="Number of lighting azimuths for sphere check.")
    args = parser.parse_args()

    cfg = load_config(args.config or f"configs/{args.exp}.yaml")
    if args.models == "all":
        default_keys = cfg.get("models") or cfg.get("footprint_models") or cfg.get("corridor_models") or list_models(args.exp)
        keys = list(default_keys)
    else:
        keys = [m.strip() for m in args.models.split(",") if m.strip()]
    seeds = [int(s.strip()) for s in args.seeds.split(",") if s.strip()]
    run_inference(
        exp=args.exp,
        stim_dir=Path(args.stim_dir),
        out_root=Path(args.out_dir),
        model_keys=keys,
        device=args.device,
        seeds=seeds,
        local_only=args.local_only,
        weights_dir=Path(args.weights_dir) if args.weights_dir else None,
        sphere_check=args.sphere_check,
        sphere_angles=args.sphere_angles,
    )


if __name__ == "__main__":
    main()
