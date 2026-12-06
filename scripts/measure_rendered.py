"""Convert inference groups to the evaluated analysis formats, without mixing in saved scores."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.measure.exp4_metrics import measure_exp4_frame
from src.measure.exp5_clip import measure_clip
from src.models.registry import MODEL_SPECS


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data))
    tmp.replace(path)


def relief(root, pred, out, key, sweep):
    from scripts.analyze_exp3 import _score_one_frame
    tag = pred.name
    for scene in sorted((root / "core_stim").glob("S*")):
        sid = scene.name
        core = {}
        for cam in ("camA_nadir", "camB_oblique"):
            with np.load(pred / sid / cam / "el35.npz") as data:
                for az in (0, 180):
                    for rot in (0, 180):
                        k = f"el35_az{az:03d}__rot{rot:03d}"
                        core[cam + "__" + k] = data[k]
        folder = out / tag
        folder.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(folder / (sid + ".npz"), **core)
        crop = out / "crop" / tag
        crop.mkdir(parents=True, exist_ok=True)
        with np.load(pred / sid / "crop/el35.npz") as data:
            np.savez_compressed(crop / (sid + ".npz"), **{
                f"az{a:03d}_rot000": data[f"el35_az{a:03d}_rot000__rot000"] for a in (0, 180)})
        if sweep:
            rows = []
            with np.load(scene / "gt_and_masks.npz") as gt, np.load(
                    pred.parent / "sweep" / tag / sid / "camA_nadir/el35.npz") as data:
                masks = [gt["camA_nadir_" + k] for k in ("gt_z", "shape", "ring")]
                for az in range(0, 360, 15):
                    for rot in (0, 180):
                        val = _score_one_frame(data[f"el35_az{az:03d}__rot{rot:03d}"], key, *masks, rot)
                        rows.append(dict(cam="camA_nadir", el=35, rot=rot, eff_az=(az+rot)%360,
                                         primary=float(val) if np.isfinite(val) else None))
            write(out / "sweep" / tag / (sid + ".json"),
                  dict(meta=dict(sign=json.loads((scene / "meta.json").read_text())["sign"]), rows=rows))
    write(out / "sphere_validity" / (tag + ".json"),
          json.loads((pred / "infer_meta.json").read_text())["sphere_validity"])


def orbit(root, pred, out, kind):
    layouts = {}
    for layout in sorted((root / "orbit").glob("L*")):
        versions = {}
        with np.load(layout / "data.npz") as archive:
            data = dict(archive)
        for version in ("orig", "mirror"):
            m = {k: v[..., ::-1] if version == "mirror" else v for k, v in data.items()}
            clips = {}
            names = ["light_ref", "light_noref", "ball"]
            if (pred / layout.name / "static" / (version + ".npz")).exists():
                names.append("static")
            refs = [ndimage.binary_erosion(c >= 255, iterations=2) for c in m["ref_cov"]]
            for clip in names:
                with np.load(pred / layout.name / clip / (version + ".npz")) as z:
                    frames = z["preds"]
                if len(frames) != 16:
                    raise ValueError(f"Incomplete clip {layout}/{clip}")
                rows = []
                for t, frame in enumerate(frames):
                    cov = m["ball_cov_ball"][t] if clip == "ball" else m["ball_cov_P0"]
                    ball = ndimage.binary_erosion(cov >= 255, iterations=2)
                    depth = np.nan_to_num(frame, nan=0., posinf=0., neginf=0.)
                    rows.append(measure_exp4_frame(depth, kind, m["depth_base"], m["align"], m["local"], ball,
                                                   [] if clip == "light_noref" else refs))
                clips[clip] = rows
            versions[version] = clips
        layouts[str(int(layout.name[1:]))] = versions
    if not layouts:
        raise ValueError("Missing orbit layouts")
    write(out / f"meas_{pred.name}.json", dict(layouts=layouts))


def factorial(root, pred, out, kind):
    for path in sorted(root.glob("stim/E*/L*/meta.json")):
        meta = json.loads(path.read_text())
        with np.load(path.parent / "masks.npz") as archive:
            m = dict(archive)
        bg = m["depth_bg"].astype(np.float64)
        excluded = np.logical_or.reduce([a.max(0) > 0 for k,a in m.items()
                                         if k.startswith(("ball_cov_", "shadow_"))])
        align = (m["ids_bg"] >= 0) & ~ndimage.binary_dilation(excluded, iterations=8) & np.isfinite(bg) & (bg > .05)
        masks = np.stack([m[k] >= 255 for k in sorted(m) if k.startswith("ball_cov_lam_")])
        smallest = masks.sum((2,3)).argmin(0)
        common = masks[smallest, np.arange(len(smallest))]
        clips = {}
        for c in meta["clips"]:
            rel = Path(c["rel_dir"])
            if rel.is_absolute() or ".." in rel.parts or len(rel.parts) != 3:
                raise ValueError(rel)
            with np.load(pred / (str(rel) + ".npz")) as z:
                frames = z["preds"]
            if len(frames) != 16:
                raise ValueError(rel)
            def flip(x):
                return x[..., ::-1] if c["mirror"] else x
            cov = m["ball_cov_cal_real"] >= 255 if c["kind"] == "cal_real" else common
            balls = [ndimage.binary_erosion(flip(a), iterations=2) for a in cov]
            values = measure_clip(frames, kind, flip(bg), flip(align), balls, meta["camera"])
            clips[c["clip"]] = {**c, **values}
        name = f'{meta["env"]}_L{meta["layout"]:02d}.json'
        write(out / "meas" / pred.name / name, dict(meta=meta, clips=clips))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("experiment", choices=["exp3","exp4","exp5"])
    p.add_argument("stimuli", type=Path)
    p.add_argument("predictions", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--sweep", action="store_true")
    args = p.parse_args()
    files = sorted(args.predictions.glob("*/infer_meta.json"))
    if not files:
        p.error("No completed inference runs")
    for meta in files:
        pred = meta.parent
        key = pred.name if pred.name in MODEL_SPECS else pred.name.rsplit("_s",1)[0]
        kind = "disp" if MODEL_SPECS[key].raw_output_type == "disparity" else "depth"
        if args.experiment == "exp3":
            relief(args.stimuli, pred, args.output, key, args.sweep)
        else:
            (orbit if args.experiment == "exp4" else factorial)(args.stimuli, pred, args.output, kind)


if __name__ == "__main__":
    main()
