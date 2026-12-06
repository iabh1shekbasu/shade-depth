import unittest

from scripts.build_final_results import paired_drift_contrasts


class DriftComparisonTest(unittest.TestCase):
    def test_opposite_signs_cancel_only_in_signed_average(self):
        result = paired_drift_contrasts([2], [-10, 10], [[1, 3]], [[-9, -11], [9, 11]])
        self.assertEqual(result["signed"]["difference_pp"], 2)
        self.assertEqual(result["absolute"], {"difference_pp": -8, "ci95_pp": [-8, -8]})

    def test_shared_layout_variation_cancels(self):
        result = paired_drift_contrasts([5], [7], [[1, 9]], [[3, 11]])
        self.assertEqual(result["signed"]["ci95_pp"], [-2, -2])
