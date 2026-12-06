"""Pinned SHADE renders, kept separate from evaluation measurements and Blender outputs."""
from contextlib import ExitStack
import hashlib
import json
import math
from pathlib import Path
import shutil
import tarfile
import tempfile

DATASET = "iabhishekbasu/SHADE"
REV = "32911fea71df94a7340c1d42235e8ff846260fd8"
HASHES = {
    "exp1": "cf1d6ac276d786fdaa04d90286a0aa0049fab1f843159bb896317cc3e5374c53",
    "exp2": "1dd67ebd42d008816d696fc7b305e66d2851fcb7eef3f0e672487c378280cbd9",
    "exp3": "48c5b04607465c1c2810a6af06391d7fde3516cc1e088b6c9e1367587a7325e8",
    "exp4": "52108e75fed1ead660a7f2abd3dc30f7d15da5eaf214e54af1ce3566d1b2bb0f",
    "exp5": "44f3ab0f037a8b997e39c68080bbb2e5578dd8c5a0006ae3a1ff07ce5b17b9d8",
    "sweep": "f2669af02fcbde7224e76b3ae3fcae4b58eedec27f8432be0fed11e51a8297b3",
}
COUNTS = dict(exp1=2700, exp2=8, exp3=480, exp4=2304, exp5=34944, sweep=23040)


def extract(archive, dest, key):
    """Only regular files below the expected prefix, staged before publication."""
    with archive.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != HASHES[key]:
            raise ValueError(f"SHA-256 mismatch for {archive}")
    prefix = Path("exp4b_relief/full_stim" if key == "sweep" else key)
    with ExitStack() as stack:
        stream = stack.enter_context(archive.open("rb"))
        if key == "sweep":
            import zstandard
            stream = stack.enter_context(zstandard.ZstdDecompressor().stream_reader(stream))
        tar = stack.enter_context(tarfile.open(fileobj=stream, mode="r|*"))
        for m in tar:
            path = Path(m.name)
            if path.is_absolute() or ".." in path.parts:
                raise ValueError(f"Unsafe path {path}")
            if m.isdir():
                continue
            if not m.isfile() or not path.is_relative_to(prefix):
                raise ValueError(f"Unexpected archive entry {path}")
            target = dest / path.relative_to(prefix)
            target.parent.mkdir(parents=True, exist_ok=True)
            with tar.extractfile(m) as src, target.open("xb") as dst:
                shutil.copyfileobj(src, dst)


def fetch(root, key):
    from huggingface_hub import hf_hub_download
    dest = root / key
    if dest.exists():
        if not (dest / ".sha256").is_file() or (dest / ".sha256").read_text() != HASHES[key]:
            raise FileExistsError(f"Unverified local directory {dest}. Use a fresh --data-dir.")
        return dest
    repo, rev, name = DATASET, REV, f"{key}_stim_v1.tar.gz"
    if key == "sweep":
        repo = "iabhishekbasu/SHADE-raw-preds"
        rev = "722793f96fb54a14dd106d3fe6884a14f18777ad"
        name = "shards/exp3_raw_renders/exp3_raw_renders_01.tar.zst"
    archive = hf_hub_download(repo, name, repo_type="dataset", revision=rev, token=False)
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp) / key
        stage.mkdir()
        extract(Path(archive), stage, key)
        validate(stage, key)
        (stage / ".sha256").write_text(HASHES[key])
        stage.rename(dest)
    return dest


def groups(root, key):
    """Yield output stem, ordered RGB paths, focal length and clockwise rotations."""
    def meta(p):
        return json.loads((p / "meta.json").read_text())
    if key in ("exp1", "exp2"):
        for p in sorted(root.glob("*/meta.json")):
            room = p.parent
            if key == "exp1":
                frames = [f for f in sorted(room.glob("*.png")) if not f.name.startswith("BG_")]
                if len(frames) != 225:
                    raise ValueError(f"Expected 225 posed images in {room}")
                yield room.name, frames, meta(room)["fx_px"], (0,)
            else:
                yield room.name, [room / f"sphere_{s}.png" for s in ("noshadow", "shadow")], 787.3166751664497, (0,)
    elif key in ("exp3", "sweep"):
        base = root / "core_stim" if key == "exp3" else root
        for p in sorted(base.glob("S*/meta.json")):
            scene = p.parent
            cams = meta(scene)["cameras"]
            for cam in ("camA_nadir", "camB_oblique"):
                els, azs = ((35,), (0, 180)) if key == "exp3" else ((20, 35, 50), range(0, 360, 15))
                for el in els:
                    paths = [scene / cam / f"el{el:02d}_az{az:03d}.png" for az in azs]
                    rots = (0, 180) if key == "exp3" else (0, 90, 180, 270)
                    yield f"{scene.name}/{cam}/el{el}", paths, cams[cam]["fx_px"], rots
            if key == "exp3":
                crop = root / "camB_cropped_stim" / scene.name
                paths = [crop / f"el35_az{az:03d}_rot000.png" for az in (0, 180)]
                yield f"{scene.name}/crop/el35", paths, cams["camB_oblique"]["fx_px"], (0, 180)
    elif key == "exp4":
        for p in sorted(root.glob("orbit/L*/meta.json")):
            layout = p.parent
            m = meta(layout)
            # Historical CAMD inference used a 50 degree fallback when metadata
            # lacked intrinsics, even though the Blender camera was set to 52.
            fallback = m["render"]["W"] / (2 * math.tan(math.radians(m.get("fov_deg", 50)) / 2))
            fx = m.get("camera", {}).get("FX", m.get("fx_px", fallback))
            for version in ("ball", "light_ref", "light_noref"):
                for view in ("orig", "mirror"):
                    yield f"{layout.name}/{version}/{view}", frames16(layout / version), fx, (0,)
    elif key == "exp5":
        for p in sorted(root.glob("stim/E*/L*/meta.json")):
            m = meta(p.parent)
            if len(m["clips"]) != 42:
                raise ValueError(f"Expected 42 conditions in {p}")
            for asset in ("plate.png", "masks.npz"):
                if not (p.parent / asset).is_file():
                    raise FileNotFoundError(p.parent / asset)
            for clip in m["clips"]:
                rel = Path(clip["rel_dir"])
                if len(rel.parts) != 3 or rel.is_absolute() or ".." in rel.parts:
                    raise ValueError(f"Unsafe clip path {rel}")
                yield str(rel), frames16(root / "clips" / rel), m["camera"]["FX"], (0,)
    else:
        raise ValueError(key)


def frames16(folder):
    return [folder / f"f{i:02d}.png" for i in range(16)]


def validate(root, key, smoke=False):
    if key == "exp5":
        from src.rendering.factorial_design import verify_layout
        for path in root.glob("stim/E*/L*/meta.json"):
            verify_layout(json.loads(path.read_text()), path)
    items = list(groups(root, key))
    n = sum(len(paths) * len(rots) for _, paths, _, rots in items)
    expected = ({"exp3": 12, "sweep": 576, "exp4": 96, "exp5": 672}.get(key, COUNTS[key])
                if smoke else COUNTS[key])
    if n != expected or len({g[0] for g in items}) != len(items):
        raise ValueError(f"Incomplete or duplicate {key} inputs in {root}: {n} vs {expected}")
    for _, paths, _, _ in items:
        for path in paths:
            if not path.is_file() or path.stat().st_size == 0:
                raise FileNotFoundError(path)
    return items
