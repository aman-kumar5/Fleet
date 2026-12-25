"""Read-only operational views over imported, versioned evidence."""
from .db.ingest import VERSION
from .db.ingest_evidence import TABLES
from .optimization import procurement_candidates


class OperationsService:
    def __init__(self, intelligence):
        self.intelligence = intelligence
        self.repo = intelligence.repository
        self.cache = {}

    def table(self, version, name):
        dataset, _ = self.intelligence.snapshot(version)
        if version == VERSION:
            available = name in TABLES and bool((dataset.details or {}).get("evidence_hashes"))
        else:
            available = "output/" + name + ".csv" in (dataset.source_hashes or {})
        if not available:
            return None
        key = (version, name)
        if key not in self.cache:
            self.cache[key] = self.repo.artifact_rows(version, name)
        return self.cache[key]

    def orders(self, version):
        if version != VERSION:
            return self.table(version, "purchase_orders")
        lines = self.table(version, "purchase_order_lines")
        headers = self.table(version, "purchase_orders")
        if lines is None or headers is None:
            return None
        dates = {r["po_id"]: r["order_date"] for r in headers}
        return [{**r, "order_date": dates.get(r["po_id"]), "ordered_kg": r["ordered_qty_kg"],
                 "order_line_id": r["po_line_id"]} for r in lines]

    def quality(self, version):
        if version != VERSION:
            receipts = self.table(version, "receipts")
            orders = self.orders(version)
            if receipts is None or orders is None:
                return None
            suppliers = {r["po_id"]: r["supplier_id"] for r in orders}
            return [{"inspection_reference": r["receipt_id"], "supplier_id": suppliers.get(r["po_id"]),
                     "material_id": r["material_id"], "inspected_kg": r["received_kg"],
                     "accepted_kg": r["accepted_kg"], "rejected_kg": r["rejected_kg"],
                     "date": r["date"], "basis": "SIMULATED_RECEIPT"} for r in receipts]
        inspections = self.table(version, "quality_inspections")
        receipts = self.table(version, "goods_receipts")
        orders = self.orders(version)
        if inspections is None or receipts is None or orders is None:
            return None
        by_receipt = {r["grn_id"]: r for r in receipts}
        suppliers = {r["po_line_id"]: r["supplier_id"] for r in orders}
        rows = []
        for inspection in inspections:
            receipt = by_receipt.get(inspection["grn_id"])
            if receipt:
                rows.append({**inspection, "supplier_id": suppliers.get(receipt["po_line_id"]),
                    "material_id": receipt["material_id"], "date": receipt["receipt_date"],
                    "inspected_kg": receipt["received_qty_kg"], "accepted_kg": receipt["accepted_qty_kg"],
                    "rejected_kg": inspection["rejected_qty_kg"], "basis": "SYNTHETIC_INSPECTION"})
        return rows

    def shipments(self, version):
        ships = self.table(version, "shipments")
        if ships is None:
            return None
        if version != VERSION:
            receipts = self.table(version, "receipts")
            by_id = {r["shipment_id"]: r for r in receipts or []}
            return [{**r, "receipt": by_id.get(r["shipment_id"])} for r in ships]
        receipts = self.table(version, "goods_receipts")
        orders = self.orders(version)
        if receipts is None or orders is None:
            return None
        by_id = {r["shipment_id"]: r for r in receipts}
        lines = {r["po_line_id"]: r for r in orders}
        return [{**r, "receipt": by_id.get(r["shipment_id"]), "order": lines.get(r["po_line_id"])} for r in ships]

    def shipment_events(self, version, shipment_id):
        rows = self.table(version, "delivery_events" if version == VERSION else "shipment_events")
        if rows is None:
            return None
        events = [{**r, "event_date": r.get("event_date", r.get("date"))}
                  for r in rows if r["shipment_id"] == shipment_id]
        return sorted(events, key=lambda r: r["event_date"] or "")

    def fleet(self, version):
        vehicles = self.table(version, "vehicles")
        trips = self.table(version, "vehicle_trips")
        if vehicles is None or trips is None:
            return None
        _, snapshot = self.intelligence.snapshot(version)
        rows = []
        for vehicle in vehicles:
            history = [t for t in trips if t["vehicle_id"] == vehicle["vehicle_id"]]
            capacity = sum(t["capacity_kg"] for t in history)
            rows.append({**vehicle, "trip_count": len(history),
                         "utilization_pct": 100*sum(t["load_kg"] for t in history)/capacity if capacity else None,
                         "recorded_available_at_snapshot": not any(
                             t["dispatch_date"] <= snapshot.isoformat() and
                             (t["return_date"] is None or snapshot.isoformat() < t["return_date"]) for t in history),
                         "basis": "Historical simulated trip records"})
        return rows

    def disruptions(self, version):
        snapshot, inventory = self.intelligence.inventory(version)
        rows = []
        for event in self.table(version, "disruption_events") or []:
            rows.append({**event, "provenance": "SYNTHETIC_OPERATIONAL", "basis": "Source event",
                         "status": "ACTIVE" if event["start_date"] <= snapshot.isoformat() <= event["end_date"]
                         else "HISTORICAL" if event["end_date"] < snapshot.isoformat() else "PLANNED"})
        for item in inventory:
            if item["cover_state"] == "LOW_COVER":
                rows.append({"event_id": f"COVER-{item['material_id']}", "event_type": "LOW_COVER",
                             "material_id": item["material_id"], "status": "DERIVED_ALERT", "provenance": "DERIVED",
                             "basis": "Available stock / 28-day mean demand below prototype 10-day threshold",
                             "days_of_cover": item["days_of_cover"]})
        for ship in self.table(version, "shipments") or []:
            planned, actual = ship.get("planned_arrival_date"), ship.get("actual_arrival_date")
            if planned and actual and actual > planned:
                rows.append({"event_id": f"DELAY-{ship['shipment_id']}", "event_type": "SHIPMENT_DELAY",
                             "shipment_id": ship["shipment_id"], "planned_date": planned, "actual_date": actual,
                             "status": "HISTORICAL", "provenance": "DERIVED", "basis": "Actual arrival after plan"})
        return rows

    def recommendation(self, version):
        # The supplied master has no qualification evidence. No sourcing decision
        # can be authorized from a listing alone.
        self.intelligence.snapshot(version)
        return {"status": "NOT_QUALIFIED", "recommendations": [],
                "reason": "No approved supplier qualification evidence is available.",
                "approval_required": True, "provenance": "DERIVED"}

    def recommend_material(self, version, material_id, required_kg, deadline_days):
        _, materials, sources = self.intelligence.materials(version)
        if not any(r["material_id"] == material_id for r in materials):
            raise ValueError("Material not found")
        # Commercial terms are frozen synthetic evidence, never qualification.
        terms = self.table(VERSION, "supplier_material_terms")
        by_supplier = {r["supplier_id"]: r for r in terms or [] if r["material_id"] == material_id}
        candidates = []
        for source in sources.get(material_id, []):
            term = by_supplier.get(source["supplier_id"], {})
            candidates.append({"supplier_id": source["supplier_id"], "qualification_status": "UNKNOWN",
                "compatible": True, "lot_size_kg": term.get("lot_size_kg"), "moq_kg": term.get("moq_kg"),
                "capacity_kg": term.get("monthly_capacity_kg"), "unit_price_inr": term.get("unit_price_inr"),
                "lead_time_days": term.get("lead_time_days")})
        return procurement_candidates(required_kg, deadline_days, candidates)
