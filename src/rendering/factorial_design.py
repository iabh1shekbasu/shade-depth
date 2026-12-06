"""Checks against the 52 evaluated layouts, taken from SHADE exp5_stim_v1 metadata."""
import json
from pathlib import Path

import numpy as np


def layout_records():
    path = Path(__file__).resolve().parents[2] / "configs/exp5_layouts.json"
    return json.loads(path.read_text())


def verify_geometry(svs, lay, env, index):
    """Reject a different randomly drawn scene even if its layout number matches."""
    ref = next(r for r in layout_records() if r["env"] == env and r["layout"] == index)
    g = lay["g"]
    cam = np.array([0., svs.camera(env).h, 0.])
    start, radius = svs.ball(g, "UP", True, -1., 0)
    end, _ = svs.ball(g, "UP", True, -1., 15)
    actual = [*g["L"], radius, np.linalg.norm(start - cam), np.linalg.norm(end - cam)]
    expected = [*ref["light"], ref["r0"], ref["start"], ref["end"]]
    if not np.allclose(expected, actual, rtol=0, atol=1e-6):
        raise ValueError(f"Geometry differs from released layout {ref['id']}. Check seed and sampler.")


def verify_layout(meta, path):
    """Check the complete 4-by-5 design, originals, mirrors and calibration."""
    expected = {(v, lam, mirror) for v in (0., .2, .5, 1.) for lam in (-1., 0., .5, 1., 1.5)
                for mirror in (False, True)}
    actual = {(c["v"], c["lam"], c["mirror"]) for c in meta["clips"] if c["kind"] == "factorial"}
    calibration = {c["mirror"] for c in meta["clips"] if c["kind"] == "cal_real"}
    if actual != expected or calibration != {False, True} or len(meta["clips"]) != 42:
        raise ValueError(f"Incomplete factorial design in {path}")
