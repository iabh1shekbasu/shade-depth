import hashlib
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import Mock, patch

import numpy as np
from PIL import Image

from src.hf_stimuli import groups, validate, extract, HASHES
from scripts.infer_hf import clip_frames, predict, run, checkpoint


class StimulusTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def meta(self, name, obj):
        path = self.root / name
        path.mkdir(parents=True)
        (path / "meta.json").write_text(json.dumps(obj))
        return path

    def test_zoe_corridor_resize_is_scoped_and_replaces_old_results(self):
        model = Mock()
        model.spec.key = "zoedepth"
        model.metadata.return_value = {}
        model.predict_corridor.return_value = np.ones((3, 4))
        model.predict.return_value = np.zeros((3, 4))
        paths = [self.root / f"sphere_{v}.png" for v in ("shadow", "noshadow")]
        for p in paths:
            Image.new("RGB", (4, 3)).save(p)
        items = [("room", paths, 500, (0,))]
        out = self.root / "out"
        run(model, "exp1", items, out, 0, False)
        self.assertEqual(model.predict.call_count, 2)
        model.predict_corridor.assert_not_called()
        run(model, "exp2", items, out, 0, True)
        self.assertEqual(model.predict_corridor.call_count, 2)
        with np.load(out / "corridors.npz") as pairs:
            np.testing.assert_array_equal(pairs["room__shadow"], np.ones((3, 4)))

    def test_room_and_corridor_counts(self):
        room = self.meta("room", {"fx_px": 500})
        (room / "BG_S1.png").touch()
        for i in range(225):
            (room / f"S1_{i}.png").touch()
        self.assertEqual(len(next(groups(self.root, "exp1"))[1]), 225)
        self.assertEqual(len(next(groups(self.root, "exp2"))[1]), 2)
        with self.assertRaises(ValueError):
            validate(self.root, "exp2")

    def test_sweep_and_crop(self):
        cams = {k: {"fx_px": 500} for k in ("camA_nadir", "camB_oblique")}
        self.meta("core_stim/S00", {"cameras": cams})
        self.meta("S00", {"cameras": cams})
        for key, n in (("exp3", 12), ("sweep", 576)):
            items = list(groups(self.root, key))
            self.assertEqual(sum(len(p) * len(r) for _, p, _, r in items), n)

    def test_clip_layout_and_resume(self):
        self.meta("orbit/L00", {"render": {"W": 512}})
        clips = [{"rel_dir": f"E1/L00/c{i}"} for i in range(42)]
        layout = self.meta("stim/E1/L00", {"camera": {"FX": 500}, "clips": clips})
        (layout / "masks.npz").touch()
        (layout / "plate.png").touch()
        self.assertEqual(len(list(groups(self.root, "exp4"))), 6)
        items = list(groups(self.root, "exp5"))
        self.assertEqual(len(items), 42)
        for path in items[0][1]:
            path.parent.mkdir(parents=True, exist_ok=True)
            Image.new("RGB", (3, 2)).save(path)
        model = Mock()
        model.metadata.return_value = {}
        model.spec.is_video = True
        model.predict_clip.return_value = np.ones((16, 2, 3))
        for _ in range(2):
            run(model, "exp5", items[:1], self.root / "out", 0, True)
        model.predict_clip.assert_called_once()
        model.predict_clip.return_value = np.ones((15, 2, 3))
        with self.assertRaises(ValueError):
            predict(model, items[0], 0, True)

    def test_orbit_video_control_repeats_first_frame(self):
        paths = [self.root / f"f{i:02d}.png" for i in range(16)]
        for i, path in enumerate(paths):
            Image.new("RGB", (3, 2), (i, 0, 0)).save(path)
        model = Mock()
        model.metadata.return_value = {}
        model.spec.is_video = True
        model.predict_clip.return_value = np.ones((16, 2, 3))
        run(model, "exp4", [("L00/light_ref/orig", paths, 525., (0,))], self.root / "out", 0, False)
        self.assertEqual(model.predict_clip.call_count, 2)
        self.assertTrue((self.root / "out/L00/static/orig.npz").exists())
        control = model.predict_clip.call_args.args[0]
        self.assertEqual([int(frame[0, 0, 0]) for frame in control], [0] * 16)

    def test_mirrored_clip_and_zero_shadow_plate(self):
        name = "E1/L00/v0.0_lam+0.0_mir"
        layout = self.meta("stim/E1/L00", {"clips": [{"rel_dir": name, "lam": 0, "mirror": True}]})
        np.savez(layout / "masks.npz", **{"ball_cov_lam_+0.00": np.array([[[1, 0, 0]]])})
        Image.new("RGB", (3, 1), "black").save(layout / "plate.png")
        frame = self.root / "clips" / name / "f00.png"
        frame.parent.mkdir(parents=True)
        im = Image.new("RGB", (3, 1), "white")
        im.putpixel((0, 0), (99, 99, 99))
        im.save(frame)
        self.assertEqual(clip_frames("L00/ball/mirror", [frame])[0].getpixel((2, 0))[0], 99)
        clean = clip_frames(name, [frame])[0]
        self.assertEqual(np.asarray(clean)[0, :, 0].tolist(), [0, 0, 255])

    def test_extract_and_refuse_traversal(self):
        path = self.root / "archive"
        for name in ("exp2/scene/image.png", "exp2/../outside"):
            with tarfile.open(path, "w:gz") as archive:
                info = tarfile.TarInfo(name)
                info.size = 1
                archive.addfile(info, io.BytesIO(b"x"))
            with patch.dict(HASHES, exp2=hashlib.sha256(path.read_bytes()).hexdigest()):
                if ".." in name:
                    with self.assertRaises(ValueError):
                        extract(path, self.root / "extract", "exp2")
                else:
                    extract(path, self.root / "extract", "exp2")
                    self.assertEqual((self.root / "extract/scene/image.png").read_bytes(), b"x")

    @patch("huggingface_hub.hf_hub_download")
    def test_checkpoint_selection(self, fetch):
        checkpoint("da2_large_rotft")
        self.assertEqual(fetch.call_args.args[1], "footprint_checkpoints/da2_large_4.5k/da2_large_rotft_fp16.pt")
        checkpoint("vda_small")
        self.assertEqual(fetch.call_args.args[1], "video_depth_anything_vits.pth")
