import unittest
import numpy as np
from scipy.ndimage import binary_dilation
from src.measure.exp2_metrics import calibrate_corridor, measure_corridor_pair
from src.measure.alignment import fit_affine_2pass


class CorridorTests(unittest.TestCase):
    def test_fit_direction_with_noise(self):
        rng = np.random.default_rng(2)
        gt = np.linspace(1, 8, 2500).reshape(50, 50)
        raw = gt * 2 + 3 + rng.normal(size=gt.shape)
        a, b = fit_affine_2pass(raw.ravel(), gt.ravel())
        np.testing.assert_allclose(calibrate_corridor(raw, "depth", gt, gt > 0), raw*a + b)

    def test_masks_disparity_and_metric(self):
        gt = np.linspace(1, 9, 6400).reshape(80, 80)
        near, far = np.zeros_like(gt, bool), np.zeros_like(gt, bool)
        near[15:30, 12:27] = True
        far[45:60, 48:63] = True
        z = gt.copy()
        z[near], z[far] = 3, 6
        gt[binary_dilation(near | far, iterations=6)] = 22
        for kind, pred in (("depth", z*2+4), ("affine_depth", z/10+1),
                           ("disparity", 4/z+3), ("metric_depth", z)):
            pair = measure_corridor_pair(pred, pred, near, far, kind, gt)
            self.assertAlmostEqual(pair["R_shadow_on"], 2)
            self.assertAlmostEqual(pair["R_shadow_off"], 2)

    def test_degenerate(self):
        with self.assertRaises(ValueError):
            calibrate_corridor(np.ones(100), "depth", np.ones(100), np.ones(100, bool))

    def test_published_pairs_and_seeds(self):
        import json
        from pathlib import Path
        from src.corridor_runs import EXTRA, STUDY_MODELS, add_corridor_runs
        root = Path(__file__).resolve().parents[1] / "results"
        data = json.loads((root / "exp2_corridors_final.json").read_text())
        models = {m["model"]: m for m in data["corridors"]}
        self.assertEqual(set(models), set(STUDY_MODELS + EXTRA))
        raw = {"corridors_per_model": {k: {"rows": [
            {"scene": r["corridor"], "R_GT": data["R_GT"]} for r in models[k]["per_corridor"]
        ]} for k in STUDY_MODELS}}
        combined = add_corridor_runs(raw, root)["corridors_per_model"]
        improved = 0
        for key, model in models.items():
            pairs = model["per_corridor"]
            self.assertEqual(len(pairs), 4)
            off, on = [np.abs(np.array([r["R_" + state] for r in pairs]) - data["R_GT"])
                       for state in ("shadow_off", "shadow_on")]
            self.assertLess(on.mean(), off.mean())
            improved += int((on < off).sum())
            if key in EXTRA:
                for row, pair in zip(combined[key]["rows"], pairs):
                    self.assertEqual(row["scene"], pair["corridor"])
                    self.assertAlmostEqual(row["R_shadow"], pair["R_shadow_on"], delta=0.00006)
                    self.assertAlmostEqual(row["R_noshadow"], pair["R_shadow_off"], delta=0.00006)
        self.assertEqual(improved, 40)
