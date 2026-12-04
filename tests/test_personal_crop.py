"""Unit tests for the cautious personal crop ranking and abstention rules."""
import unittest

import numpy as np

from smartfarm.crop import FEATURES, personalized_recommendations


class DummyModel:
    classes_ = np.array(["rice", "maize"])

    def predict_proba(self, frame):
        return np.array([[0.72, 0.28]])


def make_bundle():
    values = {
        "N": 50.0,
        "P": 40.0,
        "K": 45.0,
        "temperature": 25.0,
        "humidity": 70.0,
        "ph": 6.5,
        "rainfall": 150.0,
    }
    other = {
        "N": 40.0,
        "P": 50.0,
        "K": 55.0,
        "temperature": 27.0,
        "humidity": 60.0,
        "ph": 6.2,
        "rainfall": 100.0,
    }

    def profile(median):
        return {
            "count": 100,
            "median": dict(median),
            "q25": {key: value - 5 for key, value in median.items()},
            "q75": {key: value + 5 for key, value in median.items()},
        }

    return {
        "model": DummyModel(),
        "features": FEATURES,
        "classes": ["rice", "maize"],
        "ranges": {key: [0.0, 300.0] for key in FEATURES},
        "typical_ranges": {key: [1.0, 299.0] for key in FEATURES},
        "global_iqr_scales": {key: 5.0 for key in FEATURES},
        "class_profiles": {"rice": profile(values), "maize": profile(other)},
    }, values


class PersonalCropTests(unittest.TestCase):
    def test_returns_ranked_shortlist_inside_training_ranges(self):
        bundle, values = make_bundle()
        result = personalized_recommendations(
            bundle, values, top=2, planting_month=6,
            state="Jammu and Kashmir", district="Jammu",
        )
        self.assertEqual(result["status"], "reference_supported")
        self.assertEqual(len(result["candidates"]), 2)
        self.assertEqual(result["candidates"][0]["crop"], "rice")
        self.assertIn("match_index", result["candidates"][0])
        self.assertIn("feature_comparison", result["candidates"][0])

    def test_abstains_on_out_of_range_input(self):
        bundle, values = make_bundle()
        values["N"] = 500.0
        result = personalized_recommendations(bundle, values)
        self.assertEqual(result["status"], "unsupported")
        self.assertEqual(result["candidates"], [])
        self.assertTrue(result["reasons"])

    def test_flags_extreme_tail_inside_observed_range(self):
        bundle, values = make_bundle()
        values["N"] = 299.0
        bundle["typical_ranges"]["N"] = [10.0, 90.0]
        result = personalized_recommendations(bundle, values)
        self.assertEqual(result["status"], "caution")
        self.assertTrue(any("extreme 1% tail" in warning for warning in result["warnings"]))

    def test_rejects_non_numeric_input(self):
        bundle, values = make_bundle()
        values["N"] = "unknown"
        with self.assertRaises(ValueError):
            personalized_recommendations(bundle, values)


if __name__ == "__main__":
    unittest.main()
