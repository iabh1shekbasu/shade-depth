#!/usr/bin/env python3
"""Equal-step rotation-consistency self-distillation for Experiment 3 (DA-V2 Small/Base/Large).

Ported directly from ``exp3_multiscale_rotation_finetune/run_multiscale_finetune.py`` and
``notebooks/projectA/lib/a4_rotation_fix_lib.py``:
  - Frozen teacher predicts depth on upright 518x518 SUN397 images.
  - Trainable student predicts depth on randomly rotated images ``k in {0, 1, 2, 3}``.
  - Scale-and-shift-invariant L1 loss compares the unrotated student output to the teacher.
  - Matched training budget across scales: 10,000 steps, batch 16, lr_backbone=1e-5, lr_head=1e-4,
    AdamW (weight_decay=0.01), warmup 100 steps with cosine decay, 3 seeds (0, 1, 2),
    6,141 train / 400 held-out SUN397 photos.
"""

from __future__ import annotations

import argparse
import copy
import io
import json
import math
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import pyarrow.parquet as pq
import torch
from PIL import Image
from transformers import AutoModelForDepthEstimation

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.config import set_seed

MODEL_HF_IDS: dict[str, str] = {
    "da2_small": "depth-anything/Depth-Anything-V2-Small-hf",
    "da2_base": "depth-anything/Depth-Anything-V2-Base-hf",
    "da2_large": "depth-anything/Depth-Anything-V2-Large-hf",
}
_IMAGENET_MEAN = (0.485, 0.456, 0.406)
_IMAGENET_STD = (0.229, 0.224, 0.225)
NET_RES = 518


def ssi_normalise(depth: torch.Tensor) -> torch.Tensor:
    """Apply per-image scale-and-shift normalization (subtract median, divide by MAD)."""
    bsz = depth.shape[0]
    flat = depth.reshape(bsz, -1)
    med = flat.median(dim=1, keepdim=True).values
    mad = (flat - med).abs().mean(dim=1, keepdim=True).clamp_min(1e-6)
    return ((flat - med) / mad).reshape_as(depth)


def ssi_loss(pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    """Compute per-image scale-and-shift-invariant L1 error."""
    return (ssi_normalise(pred) - ssi_normalise(target)).abs().flatten(1).mean(dim=1)


def rot_batch(x: torch.Tensor, k: torch.Tensor) -> torch.Tensor:
    """Rotate each tensor item ``x[i]`` by ``k[i] * 90`` degrees counter-clockwise."""
    return torch.stack([torch.rot90(x[i], int(k[i]), dims=(-2, -1)) for i in range(x.shape[0])])


def _to_norm_input(x_u8: torch.Tensor) -> torch.Tensor:
    """Normalize uint8 ``(B, 3, H, W)`` images with ImageNet mean/std."""
    mean = torch.tensor(_IMAGENET_MEAN, device=x_u8.device, dtype=torch.float32).view(1, 3, 1, 1)
    std = torch.tensor(_IMAGENET_STD, device=x_u8.device, dtype=torch.float32).view(1, 3, 1, 1)
    return (x_u8.float() / 255.0 - mean) / std


def _predict_batch(model: torch.nn.Module, x_u8: torch.Tensor, amp: bool = True) -> torch.Tensor:
    """Run Depth Anything V2 forward pass on uint8 ``(B, 3, 518, 518)`` batch."""
    inp = _to_norm_input(x_u8)
    use_amp = bool(amp and x_u8.is_cuda)
    with torch.autocast(device_type="cuda", dtype=torch.bfloat16, enabled=use_amp):
        out = model(pixel_values=inp).predicted_depth
    return out.float()


def _crop_square_bytes(raw_bytes: bytes, size: int = NET_RES) -> np.ndarray | None:
    """Center-crop a SUN397 photograph to ``size x size`` RGB, filtering extreme aspect ratios."""
    pil = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
    w, h = pil.size
    if min(w, h) < 200 or max(w, h) / min(w, h) > 2.0:
        return None
    side = min(w, h)
    left, top = (w - side) // 2, (h - side) // 2
    cropped = pil.crop((left, top, left + side, top + side)).resize((size, size), Image.Resampling.BICUBIC)
    return np.asarray(cropped, dtype=np.uint8)


def load_sun397_pool(sun397_dir: Path, size: int = NET_RES, workers: int = 8) -> tuple[np.ndarray, np.ndarray]:
    """Load disjoint train (6,141) and held-out (400) SUN397 arrays from parquet shards or folders."""
    train_dir = sun397_dir / "train_6141"
    val_dir = sun397_dir / "heldout_400"
    if train_dir.is_dir() and val_dir.is_dir():
        def _load_dir(d: Path) -> np.ndarray:
            """Load and center-crop all images from a materialized split directory."""
            imgs = []
            for fp in sorted(d.glob("*.jpg")) + sorted(d.glob("*.png")):
                arr = _crop_square_bytes(fp.read_bytes(), size=size)
                if arr is not None:
                    imgs.append(arr)
            return np.stack(imgs, axis=0)

        return _load_dir(train_dir), _load_dir(val_dir)

    canonical_shards = [f"train-{i:05d}-of-00018.parquet" for i in (2, 5, 8, 11, 14, 17)]
    parquet_files = [sun397_dir / fn for fn in canonical_shards if (sun397_dir / fn).exists()]
    if not parquet_files:
        parquet_files = [sun397_dir / "data" / fn for fn in canonical_shards if (sun397_dir / "data" / fn).exists()]
    if not parquet_files:
        parquet_files = sorted(sun397_dir.glob("train-*-of-00018.parquet")) or sorted(
            (sun397_dir / "data").glob("train-*-of-00018.parquet")
        )
    if not parquet_files:
        raise FileNotFoundError(
            f"No materialized train_6141/heldout_400 folders or SUN397 parquet shards found in {sun397_dir}. "
            "Run scripts/download_sun397.py first."
        )
    all_imgs: list[np.ndarray] = []
    for pf in parquet_files:
        table = pq.read_table(pf, columns=["image"])
        entries = table.column("image").to_pylist()
        with ThreadPoolExecutor(workers) as ex:
            arrs = list(ex.map(lambda d: _crop_square_bytes(d["bytes"], size=size), entries))
        all_imgs.extend([a for a in arrs if a is not None])
    pool = np.stack(all_imgs, axis=0)
    rng = np.random.default_rng(42)
    perm = rng.permutation(len(pool))
    n_heldout = min(400, max(1, len(pool) // 10))
    return pool[perm[n_heldout:]], pool[perm[:n_heldout]]


def train_rotation_consistency(
    student: torch.nn.Module,
    teacher: torch.nn.Module,
    photos_u8: torch.Tensor,
    steps: int = 10000,
    batch: int = 16,
    lr_backbone: float = 1e-5,
    lr_head: float = 1e-4,
    warmup: int = 100,
    seed: int = 0,
    log_every: int = 100,
    amp: bool = True,
    train_backbone: bool = True,
) -> dict[str, Any]:
    """Train ``student`` via rotation-consistency self-distillation against frozen ``teacher``."""
    teacher.eval()
    for p in teacher.parameters():
        p.requires_grad_(False)
    student.train()
    bb = [p for n, p in student.named_parameters() if n.startswith("backbone")]
    hd = [p for n, p in student.named_parameters() if not n.startswith("backbone")]
    for p in hd:
        p.requires_grad_(True)
    for p in bb:
        p.requires_grad_(train_backbone)
    groups = [{"params": hd, "lr": lr_head}] + ([{"params": bb, "lr": lr_backbone}] if train_backbone else [])
    opt = torch.optim.AdamW(groups, weight_decay=0.01)
    base_lrs = [g["lr"] for g in opt.param_groups]

    gen = torch.Generator().manual_seed(seed)
    n_photos = photos_u8.shape[0]
    hist: dict[str, Any] = {
        "step": [],
        "loss": [],
        "loss_upright": [],
        "loss_turned": [],
        "seconds": [],
        "steps_done": 0,
        "seed": int(seed),
    }
    t0 = time.time()
    run_up, run_rot, n_up, n_rot, run_all = 0.0, 0.0, 0, 0, []
    for step in range(steps):
        prog = (step - warmup) / max(1, steps - warmup)
        lr_scale = (step + 1) / max(warmup, 1) if step < warmup else 0.5 * (1.0 + math.cos(math.pi * min(1.0, max(0.0, prog))))
        for grp, base_lr in zip(opt.param_groups, base_lrs):
            grp["lr"] = base_lr * lr_scale

        idx = torch.randint(n_photos, (batch,), generator=gen)
        flip = torch.rand(batch, generator=gen) < 0.5
        k = torch.randint(4, (batch,), generator=gen)
        x = photos_u8[idx.to(photos_u8.device)]
        x = torch.where(flip.view(-1, 1, 1, 1).to(x.device), x.flip(-1), x)

        with torch.no_grad():
            tgt = _predict_batch(teacher, x, amp=amp)
        pred = _predict_batch(student, rot_batch(x, k), amp=amp)
        loss_vec = ssi_loss(rot_batch(pred, -k), tgt)
        loss = loss_vec.mean()

        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(student.parameters(), 1.0)
        opt.step()

        lv = loss_vec.detach().float().cpu().numpy()
        kk = k.numpy()
        run_up += float(lv[kk == 0].sum())
        n_up += int((kk == 0).sum())
        run_rot += float(lv[kk != 0].sum())
        n_rot += int((kk != 0).sum())
        run_all.append(float(lv.mean()))
        if (step + 1) % log_every == 0 or step == steps - 1:
            hist["step"].append(step + 1)
            hist["loss"].append(round(float(np.mean(run_all)), 5))
            hist["loss_upright"].append(round(run_up / max(n_up, 1), 5))
            hist["loss_turned"].append(round(run_rot / max(n_rot, 1), 5))
            hist["seconds"].append(round(time.time() - t0, 1))
            run_up, run_rot, n_up, n_rot, run_all = 0.0, 0.0, 0, 0, []
        hist["steps_done"] = step + 1

    student.eval()
    for p in student.parameters():
        p.requires_grad_(False)
    hist["train_seconds"] = round(time.time() - t0, 2)
    return hist


def _pearson(a: torch.Tensor, b: torch.Tensor) -> torch.Tensor:
    """Compute per-image Pearson correlation across spatial pixels."""
    af = a.flatten(1) - a.flatten(1).mean(dim=1, keepdim=True)
    bf = b.flatten(1) - b.flatten(1).mean(dim=1, keepdim=True)
    return (af * bf).sum(dim=1) / (af.norm(dim=1) * bf.norm(dim=1) + 1e-12)


@torch.no_grad()
def consistency_eval(
    model: torch.nn.Module,
    photos_u8: torch.Tensor,
    reference: torch.nn.Module | None = None,
    batch: int = 16,
) -> dict[str, float]:
    """Evaluate clockwise 90/180/270-deg global consistency and upright correlation vs teacher."""
    accs: dict[str, list[float]] = {f"r_turn{90 * k}": [] for k in (1, 2, 3)}
    accs.update({f"err_turn{90 * k}": [] for k in (1, 2, 3)})
    if reference is not None:
        accs["r_upright_vs_original"] = []
        accs["err_upright_vs_original"] = []

    for i in range(0, photos_u8.shape[0], batch):
        x = photos_u8[i : i + batch]
        d0 = _predict_batch(model, x, amp=False)
        if reference is not None:
            dr = _predict_batch(reference, x, amp=False)
            accs["r_upright_vs_original"].extend(_pearson(d0, dr).cpu().tolist())
            accs["err_upright_vs_original"].extend(ssi_loss(d0, dr).cpu().tolist())
        for k in (1, 2, 3):
            kk = torch.full((x.shape[0],), -k, dtype=torch.long)
            dk = rot_batch(_predict_batch(model, rot_batch(x, kk), amp=False), -kk)
            accs[f"r_turn{90 * k}"].extend(_pearson(dk, d0).cpu().tolist())
            accs[f"err_turn{90 * k}"].extend(ssi_loss(dk, d0).cpu().tolist())
    return {k: round(float(np.median(v)), 5) for k, v in accs.items()}


def main() -> None:
    """CLI entry point for Experiment 3 equal-step rotation-consistency fine-tuning."""
    parser = argparse.ArgumentParser(description="Train DA-V2 rotation-consistency self-distillation (Exp 3).")
    parser.add_argument("--model", required=True, choices=list(MODEL_HF_IDS.keys()))
    parser.add_argument("--sun397-dir", required=True, help="Directory with SUN397 train_6141/heldout_400 or parquet shards.")
    parser.add_argument("--out-dir", required=True, help="Output directory for checkpoint and summary.json.")
    parser.add_argument("--steps", type=int, default=10000)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--eval-batch", type=int, default=16)
    parser.add_argument("--lr-backbone", type=float, default=1e-5)
    parser.add_argument("--lr-head", type=float, default=1e-4)
    parser.add_argument("--warmup", type=int, default=100)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"])
    parser.add_argument("--local-only", action="store_true")
    args = parser.parse_args()

    set_seed(args.seed)
    device = ("cuda" if torch.cuda.is_available() else "cpu") if args.device == "auto" else args.device
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    train_np, heldout_np = load_sun397_pool(Path(args.sun397_dir), size=NET_RES)
    train_u8 = torch.from_numpy(train_np).permute(0, 3, 1, 2).contiguous().to(device)
    heldout_u8 = torch.from_numpy(heldout_np).permute(0, 3, 1, 2).contiguous().to(device)

    hf_id = MODEL_HF_IDS[args.model]
    teacher = AutoModelForDepthEstimation.from_pretrained(
        hf_id,
        torch_dtype=torch.float32,
        local_files_only=args.local_only,
    ).to(device).eval()
    student = copy.deepcopy(teacher)

    base_eval = consistency_eval(teacher, heldout_u8, batch=args.eval_batch)
    hist = train_rotation_consistency(
        student=student,
        teacher=teacher,
        photos_u8=train_u8,
        steps=args.steps,
        batch=args.batch,
        lr_backbone=args.lr_backbone,
        lr_head=args.lr_head,
        warmup=args.warmup,
        seed=args.seed,
        amp=(device == "cuda"),
    )
    ft_eval = consistency_eval(student, heldout_u8, reference=teacher, batch=args.eval_batch)

    ckpt_path = out_dir / f"{args.model}_rotft_s{args.seed}_fp16.pt"
    state_fp16 = {k: v.detach().cpu().half() for k, v in student.state_dict().items()}
    torch.save(state_fp16, ckpt_path)

    summary = {
        "model": args.model,
        "checkpoint_id": hf_id,
        "steps": int(args.steps),
        "batch": int(args.batch),
        "lr_backbone": float(args.lr_backbone),
        "lr_head": float(args.lr_head),
        "seed": int(args.seed),
        "n_train": int(len(train_np)),
        "n_heldout": int(len(heldout_np)),
        "base_heldout": base_eval,
        "ft_heldout": ft_eval,
        "train_seconds": hist["train_seconds"],
        "checkpoint_saved": ckpt_path.name,
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(
        f"[Exp 3 FT {args.model} s={args.seed}] err180 {base_eval['err_turn180']:.4f} -> "
        f"{ft_eval['err_turn180']:.4f} | upright_r={ft_eval['r_upright_vs_original']:.4f} | saved {ckpt_path.name}",
        flush=True,
    )


if __name__ == "__main__":
    main()
