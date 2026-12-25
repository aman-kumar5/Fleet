"""Comparable prototype supplier measures over dated evidence."""
from collections import defaultdict
from statistics import mean, pstdev
from datetime import date


def qualification_at(history, supplier_id, material_id, snapshot):
    """Resolve explicit material-level decisions at the snapshot date."""
    if history is None:
        return {"status": "UNKNOWN", "compatible": None, "history": None}
    cutoff = snapshot.isoformat()
    records = sorted((r for r in history if r["supplier_id"] == supplier_id
                      and (material_id is None or r["material_id"] == material_id)
                      and r["effective_from"] <= cutoff), key=lambda r: r["effective_from"])
    if material_id is None or not records:
        return {"status": "UNKNOWN", "compatible": None, "history": records}
    latest = records[-1]
    expired = latest.get("effective_to") and latest["effective_to"] < cutoff
    status = "EXPIRED" if expired else latest.get("status", "UNKNOWN")
    if status not in {"QUALIFIED", "NOT_QUALIFIED", "EXPIRED", "UNKNOWN"}:
        status = "UNKNOWN"
    return {"status": status, "compatible": latest.get("compatible") if status == "QUALIFIED" else None,
            "history": records}


def supplier_evidence(supplier_id, snapshot, orders, shipments, terms, inspections):
    cutoff = snapshot.isoformat()
    latest_prices = {}
    for order in orders or []:
        day = order.get("order_date")
        price = order.get("unit_price_inr")
        if not day or day > cutoff or price is None or price <= 0:
            continue
        key = (order["material_id"], order["supplier_id"])
        if key not in latest_prices or day > latest_prices[key][0]:
            latest_prices[key] = (day, price)
    prices_by_material = defaultdict(dict)
    for (material, supplier), (_, price) in latest_prices.items():
        prices_by_material[material][supplier] = price
    price_scores = [100 * min(prices.values()) / prices[supplier_id]
                    for prices in prices_by_material.values() if supplier_id in prices and len(prices) > 1]

    lines = {r["po_line_id"]: r for r in orders or [] if "po_line_id" in r}
    lead_days = []
    for ship in shipments or []:
        order = lines.get(ship.get("po_line_id"))
        arrival = ship.get("actual_arrival_date")
        if not order or order["supplier_id"] != supplier_id or not arrival or arrival > cutoff:
            continue
        start = order.get("order_date")
        if start:
            duration = (date.fromisoformat(arrival) - date.fromisoformat(start)).days
            if duration > 0:
                lead_days.append(duration)
    lead_score = (100 / (1 + pstdev(lead_days) / mean(lead_days))) if len(lead_days) >= 3 else None

    capacities = {r["material_id"]: r["monthly_capacity_kg"] for r in terms or []
                  if r["supplier_id"] == supplier_id and (r.get("monthly_capacity_kg") or 0) > 0}
    quantities = defaultdict(float)
    for order in orders or []:
        day = order.get("order_date")
        if (order["supplier_id"] == supplier_id and day and day[:7] == cutoff[:7] and day <= cutoff
                and order["material_id"] in capacities):
            quantities[order["material_id"]] += order["ordered_kg"]
    capacity_total = sum(capacities[m] for m in quantities)
    capacity_score = (100 * max(0, 1 - sum(quantities.values()) / capacity_total)) if capacity_total else None

    quality_rows = [r for r in inspections or [] if r["supplier_id"] == supplier_id
                    and r.get("date") and cutoff[:4] + "-01-01" <= r["date"] <= cutoff]
    inspected = sum(r["inspected_kg"] for r in quality_rows)
    quality_score = 100 * (1 - sum(r["rejected_kg"] for r in quality_rows) / inspected) if inspected else None
    return {"price": mean(price_scores) if price_scores else None, "lead_consistency": lead_score,
            "capacity": capacity_score, "quality": quality_score}, {
        "comparable_materials": len(price_scores), "completed_shipments": len(lead_days),
        "capacity_materials": len(quantities), "inspection_records_ytd": len(quality_rows),
        "price_basis": "Latest order price per supplier and material, compared across listed order evidence",
        "lead_basis": "Order to actual arrival, at least three completed shipments",
        "capacity_basis": "Snapshot month orders divided by nominal monthly material capacity",
        "quality_basis": "Inspected and rejected kg in snapshot calendar year"}
