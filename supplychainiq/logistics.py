"""Logistics measures over recorded and simulated evidence."""
from collections import defaultdict


def fleet_metrics(vehicles, trips, shipments, links, snapshot):
    by_vehicle = defaultdict(list)
    for trip in trips:
        by_vehicle[trip["vehicle_id"]].append(trip)
    by_shipment = {s["shipment_id"]: s for s in shipments or []}
    trip_shipments = defaultdict(list)
    for link in links or []:
        trip_shipments[link["trip_id"]].append(link["shipment_id"])
    rows = []
    for vehicle in vehicles:
        history = by_vehicle[vehicle["vehicle_id"]]
        capacity = sum(t["capacity_kg"] for t in history)
        load = sum(t["load_kg"] for t in history)
        observed = []
        for trip in history:
            for sid in trip_shipments[trip["trip_id"]]:
                ship = by_shipment.get(sid, {})
                if ship.get("planned_arrival_date") and ship.get("actual_arrival_date"):
                    observed.append(ship["actual_arrival_date"] <= ship["planned_arrival_date"])
        busy = any(t["dispatch_date"] <= snapshot.isoformat() and
                   (t.get("return_date", t.get("available_date")) is None or
                    snapshot.isoformat() < t.get("return_date", t.get("available_date"))) for t in history)
        rows.append({**vehicle, "trip_count": len(history), "utilization_pct": 100 * load / capacity if capacity else None,
                     "empty_capacity_kg": capacity - load if capacity else None,
                     "arrival_observations": len(observed) if links is not None and shipments is not None else None,
                     "on_time_arrival_pct": 100 * sum(observed) / len(observed) if observed else None,
                     "recorded_available_at_snapshot": not busy,
                     "basis": "Simulated trips and linked shipment arrivals"})
    return rows


def shipment_tracking(ship, all_ships, returns, events):
    receipt = ship.get("receipt")
    order = ship.get("order")
    qty = ship.get("qty_kg")
    ordered = (order or {}).get("ordered_kg")
    accepted = (receipt or {}).get("accepted_kg", (receipt or {}).get("accepted_qty_kg"))
    rejected = (receipt or {}).get("rejected_kg")
    if rejected is None and receipt and accepted is not None and receipt.get("received_qty_kg") is not None:
        rejected = max(0, receipt["received_qty_kg"] - accepted)
    sid = ship["shipment_id"]
    replacements = [s for s in all_ships if s.get("replaces_shipment_id") == sid]
    receipt_id = (receipt or {}).get("receipt_id")
    related_returns = ([r for r in returns if r.get("receipt_id") == receipt_id]
                       if returns is not None and receipt_id else None)
    return {"po_line_id": ship.get("po_line_id"), "po_id": ship.get("po_id"),
            "quantity_kg": qty, "dispatch_date": ship.get("dispatch_date"),
            "planned_arrival_date": ship.get("planned_arrival_date"),
            "actual_arrival_date": ship.get("actual_arrival_date", ship.get("arrival_date")),
            "status": ship.get("status"), "accepted_kg": accepted, "rejected_kg": rejected,
            "partial_delivery": qty < ordered if qty is not None and ordered is not None else None,
            "returns": related_returns, "replacement_shipments": replacements if "shipment_kind" in ship else None,
            "timeline": events, "tracking_basis": "Recorded synthetic events; no live location feed"}
