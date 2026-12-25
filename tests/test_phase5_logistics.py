from dataclasses import replace
from datetime import date

import pandas as pd

from supplychainiq.generation.config import GenerationConfig
from supplychainiq.generation.simulator import simulate
from supplychainiq.generation.reconciliation import reconcile
from supplychainiq.logistics import fleet_metrics, shipment_tracking
from supplychainiq.optimization import optimize_single_lane
from test_generation import fixture


def test_scenario_controls_and_reconciliation():
    config = GenerationConfig(start="2026-01-01", end="2026-01-31", seed=7,
                              supplier_id=10, disruption_days=10)
    inputs = fixture()
    inputs["terms"] = pd.concat([inputs["terms"], inputs["terms"].assign(supplier_id=11, lead_time_days=4)])
    inputs["routes"] = pd.concat([inputs["routes"], inputs["routes"].assign(supplier_id=11)])
    results = {}
    for scenario in ("LEAD_TIME_INCREASE", "SHIPMENT_DELAY", "CAPACITY_REDUCTION", "ALTERNATIVE_SUPPLIER"):
        tables = simulate(replace(config, scenario=scenario, capacity_reduction=1), **inputs)
        assert all(c["status"] == "PASS" for c in reconcile(tables))
        results[scenario] = tables
    assert results["LEAD_TIME_INCREASE"]["shipments"].lead_days.max() == 8
    trips = results["CAPACITY_REDUCTION"]["vehicle_trips"]
    assert not ((trips.dispatch_date >= "2026-01-08") & (trips.dispatch_date < "2026-01-18")).any()
    orders = results["ALTERNATIVE_SUPPLIER"]["purchase_orders"]
    assert 11 in set(orders.supplier_id)
    delayed = results["SHIPMENT_DELAY"]["shipments"]
    assert not delayed.empty


def test_route_constraints_and_fleet_metrics():
    route = {"est_road_km": 50, "est_drive_days": 2, "origin_location_id": "A", "destination_location_id": "B"}
    vehicles = [{"vehicle_id": "V", "capacity_kg": 100}]
    trips = [{"vehicle_id": "V", "trip_id": "T", "dispatch_date": "2026-01-01",
              "return_date": "2026-01-03", "loaded_km": 10, "total_cost_inr": 100,
              "capacity_kg": 100, "load_kg": 60, "origin_location_id": "A", "destination_location_id": "B"}]
    result = optimize_single_lane(route, 50, "2026-01-05", vehicles, trips, deadline_days=3,
                                  traffic_multiplier=1.5, weather_delay_days=1)
    assert result["status"] == "NO_FEASIBLE_ASSIGNMENT"
    assert result["baseline_assignment"]["vehicle_id"] == "V"
    assert "DELIVERY_DEADLINE" in result["constraint_violations"][0]["reasons"]
    ships = [{"shipment_id": "S", "planned_arrival_date": "2026-01-02", "actual_arrival_date": "2026-01-03"}]
    fleet = fleet_metrics(vehicles, trips, ships, [{"trip_id": "T", "shipment_id": "S"}], date(2026, 1, 5))
    assert fleet[0]["utilization_pct"] == 60 and fleet[0]["empty_capacity_kg"] == 40
    assert fleet[0]["on_time_arrival_pct"] == 0


def test_tracking_preserves_unknowns_and_links():
    original = {"shipment_id": "S", "qty_kg": 10, "po_id": "P", "shipment_kind": "ORIGINAL",
                "receipt": {"receipt_id": "R", "accepted_kg": 8, "rejected_kg": 2},
                "order": {"ordered_kg": 20}}
    replacement = {"shipment_id": "S2", "replaces_shipment_id": "S"}
    result = shipment_tracking(original, [original, replacement], [{"receipt_id": "R", "qty_kg": 2}],
                               [{"event_date": "2026-01-01", "event_type": "ARRIVED"}])
    assert result["partial_delivery"] and result["rejected_kg"] == 2
    assert result["replacement_shipments"] == [replacement] and len(result["returns"]) == 1
    assert result["planned_arrival_date"] is None
