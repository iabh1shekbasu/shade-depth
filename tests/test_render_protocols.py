"""Regression checks for the evaluated scene designs, without Blender or a GPU."""
import unittest
from collections import Counter
from itertools import product
from pathlib import Path

import numpy as np

from src.config import load_config
from src.measure.exp5_clip import measure_clip
from src.rendering.factorial_design import layout_records, verify_layout
from src.rendering.relief_design import build_scene_catalog

ROOT = Path(__file__).resolve().parents[1]


class RenderProtocols(unittest.TestCase):
    def test_paired_reliefs(self):
        scenes = build_scene_catalog()
        self.assertEqual(len(scenes), 40)
        self.assertEqual(len({s["scene_id"] for s in scenes}), 40)
        self.assertEqual(Counter(s["shape"] for s in scenes),
                         {k: 8 for k in ("footprint_L", "footprint_R", "crater_S", "crater_M", "crater_L")})
        for a, b in zip(scenes[::2], scenes[1::2]):
            self.assertEqual((a["sign"], b["sign"]), (-1, 1))
            for key in ("shape", "material", "depth_cm", "yaw_deg"):
                self.assertEqual(a[key], b[key])
        rc = load_config(str(ROOT / "configs/exp3.yaml"))["rendering"]
        self.assertEqual(rc["camB_horizon_free_crop_xyxy"], [128, 256, 384, 512])

    def test_world_counts_and_original_ids(self):
        rows = layout_records()
        self.assertEqual(len({r["id"] for r in rows}), 52)
        self.assertEqual(Counter(r["env"] for r in rows), dict(E1=20, E2=12, E3=12, E4=8))
        self.assertEqual([r["layout"] for r in rows if r["env"] == "E1"],
                         list(range(8)) + list(range(12, 24)))

    def test_missing_mirror_rejected_even_with_42_clips(self):
        rc = load_config(str(ROOT / "configs/exp5.yaml"))["rendering"]
        clips = [dict(kind="factorial", v=v, lam=l, mirror=m) for v, l, m in
                 product(rc["visibility_grid"], rc["size_lambda_grid"], [False, True])]
        clips.extend(dict(kind="cal_real", mirror=m) for m in [False, True])
        verify_layout(dict(clips=clips), "test")
        clips[-1] = clips[-2]
        with self.assertRaises(ValueError):
            verify_layout(dict(clips=clips), "test")

    def test_clip_range_for_both_output_conventions(self):
        bg = np.linspace(1., 4., 100).reshape(10, 10)
        mask = np.zeros_like(bg, dtype=bool)
        mask[4:6, 4:6] = True
        cam = dict(FX=100., cx=5., cy=5.)
        for kind in ("disp", "depth"):
            frames = []
            for distance in np.linspace(2., 3., 16):
                z = np.where(mask, distance, bg)
                frames.append(3 * (1/z if kind == "disp" else z) + 2)
            result = measure_clip(frames, kind, bg, ~mask, [mask]*16, cam)
            self.assertAlmostEqual(result["delta_range"], 1.)
