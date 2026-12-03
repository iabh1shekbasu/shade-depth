"""Download exact CV8508 model checkpoints from Hugging Face Hub and PyTorch Hub."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from huggingface_hub import snapshot_download

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.models.registry import MODEL_SPECS

_HF_REPOS_EXTRA = {
    "depthcrafter": [
        "tencent/DepthCrafter",
        "stabilityai/stable-video-diffusion-img2vid-xt",
    ],
}


def download_checkpoints(model_keys: list[str], cache_dir: Path | None = None, dry_run: bool = False) -> None:
    """Download Hugging Face or TorchHub checkpoints for the selected model keys."""
    for key in model_keys:
        if key not in MODEL_SPECS:
            raise KeyError(f"Unknown model key: {key}")
        spec = MODEL_SPECS[key]
        if key.endswith("_rotft"):
            print(f"[SKIP] {key}: rotation-fine-tuned checkpoint is produced by Exp 3 training.")
            continue
        if key in ("metric3d_vitl", "dsine"):
            print(f"[TORCH.HUB] {key}: fetched automatically on first load ({spec.checkpoint_id}).")
            continue
        repos = _HF_REPOS_EXTRA.get(key, [spec.checkpoint_id])
        for repo_id in repos:
            if dry_run:
                print(f"[DRY-RUN] snapshot_download({repo_id!r})")
            else:
                print(f"[DOWNLOAD] {key} -> {repo_id}")
                snapshot_download(repo_id=repo_id, cache_dir=str(cache_dir) if cache_dir else None)


def main() -> None:
    """CLI entry point for downloading model weights."""
    parser = argparse.ArgumentParser(description="Download exact CV8508 model checkpoints.")
    parser.add_argument("--models", default="all", help="'all' or comma-separated model keys.")
    parser.add_argument("--cache-dir", default=None, help="Optional Hugging Face cache directory.")
    parser.add_argument("--dry-run", action="store_true", help="Print checkpoint IDs without downloading.")
    args = parser.parse_args()
    keys = list(MODEL_SPECS.keys()) if args.models == "all" else [m.strip() for m in args.models.split(",") if m.strip()]
    download_checkpoints(keys, cache_dir=Path(args.cache_dir) if args.cache_dir else None, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
