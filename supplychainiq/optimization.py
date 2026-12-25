"""Constrained prototype decisions over explicit evidence."""
from math import isfinite
from .inventory import round_order


def procurement_candidates(required_kg, deadline_days, candidates):
    if not isfinite(required_kg) or not isfinite(deadline_days) or required_kg <= 0 or deadline_days < 0:
        raise ValueError("Positive quantity and nonnegative deadline required")
    feasible, rejected = [], []
    for candidate in candidates:
        reasons = []
        if candidate.get("qualification_status") != "QUALIFIED":
            reasons.append("NOT_QUALIFIED")
        if candidate.get("compatible") is not True:
            reasons.append("COMPATIBILITY_UNVERIFIED" if candidate.get("compatible") is None else "INCOMPATIBLE")
        lot = candidate.get("lot_size_kg")
        moq = candidate.get("moq_kg")
        capacity = candidate.get("capacity_kg")
        price = candidate.get("unit_price_inr")
        lead = candidate.get("lead_time_days")
        if (any(v is None or not isfinite(v) or v < 0 for v in (lot, moq, capacity, price, lead))
                or lot == 0):
            reasons.append("MISSING_OR_INVALID_TERMS")
            quantity = None
        else:
            quantity = round_order(required_kg, moq, lot)
            if quantity > capacity:
                reasons.append("CAPACITY")
            if lead > deadline_days:
                reasons.append("DELIVERY_DEADLINE")
        if reasons:
            rejected.append({"supplier_id": candidate["supplier_id"], "reasons": reasons})
        else:
            feasible.append({"supplier_id": candidate["supplier_id"], "quantity_kg": quantity,
                             "estimated_cost_inr": quantity*price, "lead_time_days": lead,
                             "expected_delivery_days": lead,
                             "constraints": {"moq_kg": moq, "lot_size_kg": lot, "capacity_kg": capacity,
                                             "deadline_days": deadline_days}})
    feasible.sort(key=lambda r: (r["estimated_cost_inr"], r["lead_time_days"], r["supplier_id"]))
    return {"status": "AVAILABLE" if feasible else "NO_FEASIBLE_SOURCE",
            "recommendation": feasible[0] if feasible else None, "alternatives": feasible[1:],
            "rejected": rejected, "approval_required": True,
            "selection_reason": "Lowest estimated cost among qualified, compatible and feasible single-supplier offers"
                                if feasible else "No candidate meets all required evidence and constraints"}


def optimize_single_lane(route, shipment_kg, departure, vehicles, trips, deadline_days=None,
                         traffic_multiplier=1.0, weather_delay_days=0.0):
    """Enumerate feasible single-load assignments using historical cost/km estimates."""
    if (not all(isfinite(v) for v in (shipment_kg, traffic_multiplier, weather_delay_days))
            or shipment_kg <= 0 or traffic_multiplier <= 0 or weather_delay_days < 0
            or (deadline_days is not None and (not isfinite(deadline_days) or deadline_days < 0))):
        raise ValueError("Invalid shipment or travel assumptions")
    distance = route["est_road_km"]
    drive = route.get("est_drive_days")
    duration = drive * traffic_multiplier + weather_delay_days if drive is not None else None
    candidates, rejected = [], []
    rates = {}
    for vehicle in vehicles:
        vid = vehicle["vehicle_id"]
        history = [t for t in trips if t["vehicle_id"] == vid]
        busy = any(t["dispatch_date"] <= departure and
                   (t.get("return_date", t.get("available_date")) is None or
                    departure < t.get("return_date", t.get("available_date"))) for t in history)
        usable = [t for t in history if t["dispatch_date"] < departure and t.get("loaded_km", 0) > 0]
        if usable:
            rates[vid] = sum(t["total_cost_inr"] for t in usable) / sum(t["loaded_km"] for t in usable)
        reasons = []
        if vehicle["capacity_kg"] <= 0 or vehicle["capacity_kg"] < shipment_kg:
            reasons.append("CAPACITY")
        if busy:
            reasons.append("RECORDED_ASSIGNMENT")
        if not usable:
            reasons.append("COST_EVIDENCE_MISSING")
        if deadline_days is not None:
            if duration is None:
                reasons.append("TRAVEL_TIME_UNKNOWN")
            elif duration > deadline_days:
                reasons.append("DELIVERY_DEADLINE")
        if reasons:
            rejected.append({"vehicle_id": vid, "reasons": reasons})
            continue
        candidates.append({"vehicle_id": vid, "estimated_cost_inr": rates[vid]*distance,
                           "utilization_pct": 100*shipment_kg/vehicle["capacity_kg"],
                           "estimated_km": distance, "estimated_days": duration})
    candidates.sort(key=lambda r: (r["estimated_cost_inr"], r["vehicle_id"]))
    lane = [t for t in trips if route.get("origin_location_id") is not None
            and t.get("origin_location_id") == route["origin_location_id"]
            and t.get("destination_location_id") == route.get("destination_location_id")
            and t["dispatch_date"] < departure and t["vehicle_id"] in rates]
    baseline = None
    if lane:
        last = max(lane, key=lambda t: (t["dispatch_date"], t["vehicle_id"]))
        vid = last["vehicle_id"]
        capacity = next(v["capacity_kg"] for v in vehicles if v["vehicle_id"] == vid)
        baseline = {"vehicle_id": vid, "estimated_cost_inr": rates[vid] * distance,
                    "feasible": any(c["vehicle_id"] == vid for c in candidates),
                    "utilization_pct": 100 * shipment_kg / capacity if capacity > 0 else None, "estimated_km": distance,
                    "estimated_days": duration, "basis": "Most recent recorded lane vehicle"}
    return {"status": "AVAILABLE" if candidates else "NO_FEASIBLE_ASSIGNMENT",
            "assignment": candidates[0] if candidates else None, "alternatives": candidates[1:],
            "rejected": rejected, "estimated_km": route["est_road_km"],
            "baseline_assignment": baseline, "constraint_violations": rejected,
            "travel_assumptions": {"traffic_multiplier": traffic_multiplier, "weather_delay_days": weather_delay_days,
                                   "deadline_days": deadline_days, "estimated_days": duration},
            "basis": "Single lane, historical cost per loaded km and recorded assignments",
            "provenance": "OPTIMIZATION_OUTPUT", "distance_basis": "ESTIMATED"}
