import unittest
import pandas as pd
from data_access import load_operational, load_offline_evaluation, validate_features, require_qualified_candidates


class DataAccessTests(unittest.TestCase):
    def test_operational_tables(self):
        self.assertEqual(len(load_operational("materials", "training")), 112)
        self.assertEqual(len(load_operational("inventory_current")), 112)

    def test_ground_truth_not_operational(self):
        with self.assertRaises(ValueError):
            load_operational("supplier_latent")
        with self.assertRaises(ValueError):
            load_operational("../ground_truth/supplier_latent")

    def test_latent_features_rejected(self):
        with self.assertRaises(ValueError):
            validate_features(pd.DataFrame({"latent_on_time_probability": [0.9]}))

    def test_evaluation_is_separate(self):
        self.assertIn("latent_on_time_probability", load_offline_evaluation())

    def test_unqualified_rejected(self):
        with self.assertRaises(ValueError):
            require_qualified_candidates(pd.DataFrame({"qualification_status": ["NOT_QUALIFIED"]}))
        with self.assertRaises(ValueError):
            require_qualified_candidates(pd.DataFrame({"supplier_id": [1]}))


if __name__ == "__main__":
    unittest.main()
