from supplychainiq.optimization import optimize_single_lane, procurement_candidates
from supplychainiq.scoring import supplier_score


def test_procurement_constraints_and_qualification():
    base = {"compatible": True, "qualification_status": "QUALIFIED", "lot_size_kg": 10,
            "moq_kg": 20, "capacity_kg": 100, "unit_price_inr": 5, "lead_time_days": 3}
    result = procurement_candidates(23, 4, [
        {**base, "supplier_id": 1}, {**base, "supplier_id": 2, "qualification_status": "UNKNOWN"},
        {**base, "supplier_id": 3, "capacity_kg": 10}, {**base, "supplier_id": 4, "lead_time_days": 5}])
    assert result["recommendation"]["quantity_kg"] == 30
    assert result["recommendation"]["estimated_cost_inr"] == 150
    assert len(result["rejected"]) == 3
    assert result["approval_required"]


def test_lane_capacity_and_availability():
    vehicles = [{"vehicle_id": "A", "capacity_kg": 100}, {"vehicle_id": "B", "capacity_kg": 20}]
    trips = [{"vehicle_id": "A", "dispatch_date": "2026-01-01", "return_date": "2026-01-03",
              "loaded_km": 10, "total_cost_inr": 100}]
    result = optimize_single_lane({"est_road_km": 50}, 30, "2026-01-02", vehicles, trips)
    assert result["status"] == "NO_FEASIBLE_ASSIGNMENT"
    result = optimize_single_lane({"est_road_km": 50}, 30, "2026-01-03", vehicles, trips)
    assert result["assignment"]["estimated_cost_inr"] == 500


def test_partial_supplier_score_never_qualifies():
    result = supplier_score({"on_time_pct": 90, "rejected_pct": 2, "qualification_status": "UNKNOWN"})
    assert result["status"] == "PARTIAL"
    assert result["components"]["price"] is None
    assert result["sourcing_eligible"] is False
