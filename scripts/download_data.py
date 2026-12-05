"""Fetch the pinned SHADE evaluation bundle for CPU reproduction."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import tarfile
import tempfile

REPO_ID = "iabhishekbasu/SHADE"
REVISION = "d6c3d2f30a21c254bff84a63c8559018b5c002b2"
ARCHIVE = "shade_eval_bundle_v1.tar.gz"
SHA256 = "f65d618b6c3e4c98f72a05c1b6b9e298b32bc164c619d19872b3e0fc89792de2"
DEFAULT_DIR = Path(__file__).resolve().parents[1] / "data"
FILES = ("exp1/per_room_readouts.json", "exp2/corridors_meas.json",
         "exp3/core_and_crop_meas.json")
FOLDERS = ("exp3/full_meas", "exp4/stim_orbit", "exp4/meas_orbit",
           "exp5/meas", "exp5/meas_linz", "exp5/meas_v0_clean")


def ready(root):
    return (all((root / name).is_file() for name in FILES)
            and all(next((root / name).rglob("*.json"), None) for name in FOLDERS))


def unpack(archive, root):
    """Verify before extraction. Preserve unrelated files and local measurements."""
    with archive.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != SHA256:
            raise ValueError(f"SHA-256 mismatch for {archive}. Refresh the Hugging Face cache.")
    root = root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp)
        with tarfile.open(archive, "r:gz") as bundle:
            for member in bundle:
                path = Path(member.name)
                if path.is_absolute() or ".." in path.parts:
                    raise ValueError(f"Unsafe archive path: {path}")
                if member.isdir():
                    continue
                if not member.isfile() or path.parts[0] not in {"exp1", "exp2", "exp3", "exp4", "exp5"}:
                    raise ValueError(f"Unexpected archive member: {path}")
                target = stage / path
                target.parent.mkdir(parents=True, exist_ok=True)
                with bundle.extractfile(member) as src, target.open("xb") as dst:
                    shutil.copyfileobj(src, dst)
        if not ready(stage):
            raise ValueError("Incomplete SHADE evaluation bundle")
        pending = []
        for src in stage.rglob("*"):
            if not src.is_file():
                continue
            dst = root / src.relative_to(stage)
            if dst.resolve() != dst:
                raise ValueError(f"Refusing symlink destination: {dst}")
            if dst.exists():
                if not dst.is_file() or not same_file_contents(src, dst):
                    raise FileExistsError(f"Local data differs at {dst}. Choose a fresh SHADE_DATA_DIR.")
            else:
                pending.append((src, dst))
        for src, dst in pending:
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)


def same_file_contents(a, b):
    with a.open("rb") as x, b.open("rb") as y:
        return hashlib.file_digest(x, "sha256").digest() == hashlib.file_digest(y, "sha256").digest()


def ensure_data(root):
    if ready(root):
        return
    from huggingface_hub import hf_hub_download

    print(f"Fetching {ARCHIVE} from {REPO_ID} (43.3 MiB, cached when available)", flush=True)
    archive = hf_hub_download(repo_id=REPO_ID, repo_type="dataset", revision=REVISION,
                              filename=ARCHIVE, token=False)
    unpack(Path(archive), root)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=os.getenv("SHADE_DATA_DIR") or DEFAULT_DIR)
    args = parser.parse_args()
    ensure_data(args.data_dir)
    print(f"SHADE measurements ready in {args.data_dir}")
