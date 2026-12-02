"""Download and reconstruct exact CV8508 SUN397 splits (30 test + 6,141 train + 400 held-out)."""

from __future__ import annotations

import argparse
import io
import json
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from huggingface_hub import HfApi, hf_hub_download
from PIL import Image

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.config import REPO_ROOT


def _resolve_repo_shard(shard_name: str, repo_files: list[str]) -> str:
    """Resolve short manifest shard names (e.g. ``test-00003.parquet``) to exact HF repo paths."""
    if shard_name in repo_files:
        return shard_name
    stem = Path(shard_name).stem
    for candidate in repo_files:
        if candidate.endswith(".parquet") and Path(candidate).name.startswith(stem):
            return candidate
    return shard_name if shard_name.startswith("data/") else f"data/{shard_name}"


def _save_jpeg_bytes(raw_bytes: bytes, out_path: Path) -> None:
    """Write image bytes as RGB PNG/JPG."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    Image.open(io.BytesIO(raw_bytes)).convert("RGB").save(out_path)


def reconstruct_sun397_splits(
    out_dir: Path,
    test_manifest_path: Path,
    splits_path: Path,
    dry_run: bool = False,
) -> None:
    """Download required ``tanganke/sun397`` parquet shards and materialize exact splits by ID."""
    test_manifest = json.loads(test_manifest_path.read_text(encoding="utf-8"))
    splits_cfg = json.loads(splits_path.read_text(encoding="utf-8"))
    dataset_id = splits_cfg["dataset"]
    ft_cfg = splits_cfg["rotation_finetune_pool"]

    print(
        f"SUN397 plan: {splits_cfg['zero_shot_test']['n_photos']} zero-shot test photos + "
        f"{ft_cfg['n_train']} train + {ft_cfg['n_heldout']} held-out from {dataset_id}"
    )
    if dry_run:
        print("Parquet shards for fine-tuning:", ft_cfg["parquet_shards"])
        print("Test manifest entries:", len(test_manifest))
        return

    # 1. Materialize 30 zero-shot test photos by exact manifest shard and row index.
    test_dir = out_dir / "test_30"
    test_dir.mkdir(parents=True, exist_ok=True)
    repo_files = HfApi().list_repo_files(dataset_id, repo_type="dataset")
    shards_cache: dict[str, pq.ParquetFile] = {}
    for idx, rec in enumerate(test_manifest):
        raw_shard = rec.get("shard", f"data/train-{int(rec.get('shard_id', 0)):05d}-of-00018.parquet")
        shard_rel = _resolve_repo_shard(raw_shard, repo_files)
        if shard_rel not in shards_cache:
            local_pq = hf_hub_download(repo_id=dataset_id, filename=shard_rel, repo_type="dataset")
            shards_cache[shard_rel] = pq.ParquetFile(local_pq)
        row_idx = int(rec.get("row", rec.get("row_idx", idx)))
        table = shards_cache[shard_rel].read(columns=["image"])
        img_struct = table["image"][row_idx].as_py()
        _save_jpeg_bytes(img_struct["bytes"], test_dir / f"sun397_test_{idx:02d}.png")

    # 2. Materialize 6,141 train + 400 held-out photos from exact parquet shards with seed 42.
    all_bytes: list[bytes] = []
    for shard_rel in ft_cfg["parquet_shards"]:
        local_pq = hf_hub_download(repo_id=dataset_id, filename=shard_rel, repo_type="dataset")
        table = pq.read_table(local_pq, columns=["image"])
        for entry in table["image"].to_pylist():
            all_bytes.append(entry["bytes"])

    rng = np.random.default_rng(42)
    perm = rng.permutation(len(all_bytes))
    n_heldout = int(ft_cfg["n_heldout"])
    for out_idx, src_idx in enumerate(perm[:n_heldout]):
        _save_jpeg_bytes(all_bytes[int(src_idx)], out_dir / "heldout_400" / f"val_{out_idx:04d}.jpg")
    for out_idx, src_idx in enumerate(perm[n_heldout:]):
        _save_jpeg_bytes(all_bytes[int(src_idx)], out_dir / "train_6141" / f"train_{out_idx:05d}.jpg")
    print(f"Materialized 30 test, {n_heldout} held-out, and {len(perm) - n_heldout} train SUN397 photos in {out_dir}")


def main() -> None:
    """CLI entry point for SUN397 split reconstruction."""
    parser = argparse.ArgumentParser(description="Reconstruct exact CV8508 SUN397 splits from tanganke/sun397.")
    parser.add_argument("--out", default="data/sun397")
    parser.add_argument("--test-manifest", default=str(REPO_ROOT / "configs" / "sun397_test_manifest.json"))
    parser.add_argument("--splits", default=str(REPO_ROOT / "configs" / "sun397_splits.json"))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    reconstruct_sun397_splits(Path(args.out), Path(args.test_manifest), Path(args.splits), dry_run=args.dry_run)


if __name__ == "__main__":
    main()
