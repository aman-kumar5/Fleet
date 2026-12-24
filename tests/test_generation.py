from dataclasses import replace
import unittest
import pandas as pd
from supplychainiq.generation.config import GenerationConfig, SCENARIOS
from supplychainiq.generation.simulator import simulate
from supplychainiq.generation.reconciliation import reconcile
from supplychainiq.generation.random_inputs import event_rng


def fixture():
    return {
        "plan": pd.DataFrame([{"month":"2026-01-01", "product_id":"P1", "planned_pieces":3100}]),
        "bom": pd.DataFrame([{"product_id":"P1", "material_id":1, "kg_per_piece":10.0}]),
        "terms": pd.DataFrame([{"material_id":1, "supplier_id":10, "lead_time_days":3,
                                "unit_price_inr":20, "moq_kg":100, "lot_size_kg":100,
                                "monthly_capacity_kg":100000}]),
        "opening": {1:100.0},
        "vehicles": pd.DataFrame([{"vehicle_id":"V1", "capacity_kg":1000},
                                   {"vehicle_id":"V2", "capacity_kg":1000}]),
        "routes": pd.DataFrame([{"supplier_id":10, "est_road_km":100.0}]),
    }


class GenerationTests(unittest.TestCase):
    def setUp(self):
        self.config = GenerationConfig(start="2026-01-01", end="2026-01-31", seed=7)

    def test_all_scenarios_reconcile(self):
        for scenario in SCENARIOS:
            with self.subTest(scenario=scenario):
                tables = simulate(replace(self.config, scenario=scenario), **fixture())
                self.assertTrue(all(c["status"] == "PASS" for c in reconcile(tables)))
                self.assertGreater(len(tables["purchase_orders"]), 0)
                self.assertTrue((tables["purchase_orders"].supplier_id == 10).all())

    def test_reproducibility(self):
        a = simulate(self.config, **fixture())
        b = simulate(self.config, **fixture())
        for name in a:
            pd.testing.assert_frame_equal(a[name], b[name])

    def test_partial_retry_and_returns(self):
        config = replace(self.config, partial_probability=1, delivery_retry_probability=1,
                         return_probability=1, rejection_rate=1)
        tables = simulate(config, **fixture())
        self.assertTrue(all(c["status"] == "PASS" for c in reconcile(tables)))
        self.assertIn("DELIVERY_ATTEMPT_FAILED", set(tables["shipment_events"].event_type))
        self.assertGreater(len(tables["receipts"]), 0)
        self.assertTrue((tables["receipts"].rejected_kg > 0).all())

    def test_supplier_disruption_blocks_dispatch(self):
        tables = simulate(replace(self.config, scenario="SUPPLIER_DISRUPTION",
                                  supplier_id=10, disruption_days=10), **fixture())
        self.assertIn("SUPPLIER_DELAY", set(tables["shipment_events"].event_type))
        dispatch = tables["shipments"].dispatch_date.dropna()
        self.assertFalse(((dispatch >= "2026-01-08") & (dispatch < "2026-01-18")).any())

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            simulate(replace(self.config, supplier_id=999), **fixture())
        with self.assertRaises(ValueError):
            simulate(replace(self.config, scrap_rate=-1), **fixture())
        inputs = fixture()
        inputs["opening"] = {1:-1}
        with self.assertRaises(ValueError):
            simulate(self.config, **inputs)

    def test_linked_replacements_preserve_original_procurement(self):
        config = replace(self.config, rejection_rate=1, return_probability=0,
                         cancellation_probability=0, delivery_retry_probability=0,
                         max_replacement_attempts=2)
        tables = simulate(config, **fixture())
        checks = reconcile(tables)
        self.assertTrue(all(c["status"] == "PASS" for c in checks), checks)
        ships = tables["shipments"]
        replacements = ships[ships.shipment_kind.eq("REPLACEMENT")]
        self.assertEqual(set(replacements.replacement_attempt), {1, 2})
        self.assertTrue(replacements.replaces_receipt_id.isin(tables["receipts"].receipt_id).all())
        self.assertTrue(replacements.return_id.isin(tables["returns"].return_id).all())
        self.assertTrue(tables["returns"].return_kind.eq("REJECTED").all())
        broken = {k: v.copy() for k, v in tables.items()}
        broken["shipments"].loc[replacements.index[0], "replaces_receipt_id"] = "missing"
        self.assertTrue(any(c["status"] == "FAIL" for c in reconcile(broken)))

    def test_paired_inputs_are_independent_of_scenario_branch(self):
        baseline = simulate(self.config, **fixture())
        transport = simulate(replace(self.config, scenario="TRANSPORT_DISRUPTION"), **fixture())
        pd.testing.assert_frame_equal(baseline["production_daily"], transport["production_daily"])
        a = baseline["vehicle_trips"]
        b = transport["vehicle_trips"]
        common = a.merge(b, on=["vehicle_id", "dispatch_date"], suffixes=("_a", "_b"))
        self.assertGreater(len(common), 0)
        self.assertTrue((common.simulated_rain_mm_a == common.simulated_rain_mm_b).all())
        self.assertTrue((common.simulated_traffic_index_a == common.simulated_traffic_index_b).all())
        self.assertNotEqual(event_rng(7, "a").random(), event_rng(8, "a").random())
        self.assertEqual(event_rng(7, "a").random(), event_rng(7, "a").random())


if __name__ == "__main__":
    unittest.main()
