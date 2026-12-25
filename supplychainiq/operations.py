"""Read-only operational views over imported, versioned evidence."""
from datetime import timedelta
from .db.ingest import VERSION
from .optimization import procurement_candidates
from .scoring import ScoreWeights, supplier_score
from .supplier_intelligence import qualification_at, supplier_evidence
from .logistics import fleet_metrics, shipment_tracking


class OperationsService:
    def __init__(self, intelligence):
        self.intelligence = intelligence
        self.repo = intelligence.repository
        self.cache = {}

    def table(self, version, name):
        dataset, _ = self.intelligence.snapshot(version)
        if version == VERSION:
            available = f"synthetic/{name}.csv" in (dataset.details or {}).get("evidence_hashes", {})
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
            return None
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

    def receipt_quality(self, version):
        receipts = self.table(version, "receipts") if version != VERSION else None
        if receipts is None:
            return None
        return {"received_kg": sum(r["received_kg"] for r in receipts),
                "accepted_kg": sum(r["accepted_kg"] for r in receipts),
                "rejected_kg": sum(r["rejected_kg"] for r in receipts),
                "basis": "SIMULATED_RECEIPT_OUTCOMES"}

    def quality_summary(self, version, supplier_id=None):
        _, snapshot = self.intelligence.snapshot(version)
        rows = self.quality(version)
        if rows is None:
            return {"status": "NOT_AVAILABLE", "inspected_kg": None, "accepted_kg": None,
                    "rejected_kg": None, "rejected_pct": None, "partial_rejections": None, "trends": []}
        rows = [r for r in rows if r.get("date") and r["date"] <= snapshot.isoformat()
                and (supplier_id is None or r["supplier_id"] == supplier_id)]
        if supplier_id is not None and not rows:
            return {"status": "INSUFFICIENT_DATA", "inspected_kg": None, "accepted_kg": None,
                    "rejected_kg": None, "rejected_pct": None, "partial_rejections": None, "trends": []}
        months = {}
        for r in rows:
            month = r["date"][:7]
            bucket = months.setdefault(month, {"month": month, "inspected_kg": 0, "accepted_kg": 0,
                                                "rejected_kg": 0, "partial_rejections": 0})
            for field in ("inspected_kg", "accepted_kg", "rejected_kg"):
                bucket[field] += r[field]
            bucket["partial_rejections"] += int(r["accepted_kg"] > 0 and r["rejected_kg"] > 0)
        trends = [months[m] for m in sorted(months)]
        totals = {field: sum(m[field] for m in trends)
                  for field in ("inspected_kg", "accepted_kg", "rejected_kg", "partial_rejections")}
        return {"status": "AVAILABLE" if rows else "INSUFFICIENT_DATA", **totals,
                "rejected_pct": 100 * totals["rejected_kg"] / totals["inspected_kg"]
                                if totals["inspected_kg"] else None, "trends": trends}

    def supplier_score(self, version, supplier_id, profile, weights=ScoreWeights()):
        _, snapshot = self.intelligence.snapshot(version)
        components, basis = supplier_evidence(
            supplier_id, snapshot, self.orders(version),
            self.table(version, "shipments"), self.table(version, "supplier_material_terms"),
            self.quality(version))
        qualification = qualification_at(self.table(version, "supplier_qualifications"), supplier_id, None, snapshot)
        return {**supplier_score(profile, weights, components), "evidence_basis": basis,
                "qualification_history": qualification["history"]}

    def shipments(self, version):
        ships = self.table(version, "shipments")
        if ships is None:
            return None
        if version != VERSION:
            receipts = self.table(version, "receipts")
            by_id = {r["shipment_id"]: r for r in receipts or []}
            orders = {r["po_id"]: r for r in self.orders(version) or []}
            return [{**r, "receipt": by_id.get(r["shipment_id"]), "order": orders.get(r["po_id"])} for r in ships]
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
        if trips is None:
            return None
        _, snapshot = self.intelligence.snapshot(version)
        if vehicles is None:
            vehicles = list({t["vehicle_id"]: {"vehicle_id": t["vehicle_id"], "capacity_kg": t["capacity_kg"],
                                               "vehicle_type": None} for t in trips}.values())
        links = self.table(version, "trip_shipments")
        if links is None and version != VERSION:
            links = [{"trip_id": t["trip_id"], "shipment_id": t["shipment_id"]}
                     for t in trips if t.get("shipment_id")]
        return fleet_metrics(vehicles, trips, self.table(version, "shipments"), links, snapshot)

    def fleet_summary(self, version):
        vehicles = self.fleet(version)
        if vehicles is None:
            return {"status": "NOT_AVAILABLE", "vehicle_count": None}
        trips = self.table(version, "vehicle_trips")
        capacity = sum(t["capacity_kg"] for t in trips)
        load = sum(t["load_kg"] for t in trips)
        return {"status": "AVAILABLE", "vehicle_count": len(vehicles),
                "available_count": sum(v["recorded_available_at_snapshot"] for v in vehicles),
                "trip_count": len(trips), "utilization_pct": 100 * load / capacity if capacity else None,
                "empty_capacity_kg": capacity - load if capacity else None,
                "vehicle_classes": sorted({v["vehicle_type"] for v in vehicles if v.get("vehicle_type")}),
                "basis": "Simulated recorded trips; availability at snapshot"}

    def shipment_profile(self, version, shipment):
        return shipment_tracking(shipment, self.shipments(version) or [], self.table(version, "returns"),
                                 self.shipment_events(version, shipment["shipment_id"]))

    def disruptions(self, version):
        snapshot, inventory = self.intelligence.inventory(version)
        rows = []
        for event in self.table(version, "disruption_events") or []:
            rows.append({**event, "provenance": "SYNTHETIC_OPERATIONAL", "basis": "Source event",
                         "explanation": event.get("description") or "Recorded synthetic disruption",
                         "evidence": [{"type": "disruption_event", "id": event["event_id"]}],
                         "status": "ACTIVE" if event["start_date"] <= snapshot.isoformat() <= event["end_date"]
                         else "HISTORICAL" if event["end_date"] < snapshot.isoformat() else "PLANNED"})
        counts = dict(self.repo.listed_source_counts())
        unmet = self.repo.unmet_by_material(version, snapshot - timedelta(days=27), snapshot)
        terms = self.table(version, "supplier_material_terms")
        lead = {}
        for term in terms or []:
            m, days = term["material_id"], term.get("lead_time_days")
            if days is not None:
                lead[m] = min(lead.get(m, days), days)
        for item in inventory:
            mid = item["material_id"]
            evidence = [{"type": "material_snapshot", "id": str(mid)}]
            if item["cover_state"] == "LOW_COVER":
                rows.append({"event_id": f"COVER-{item['material_id']}", "event_type": "LOW_COVER",
                             "material_id": item["material_id"], "status": "DERIVED_ALERT", "provenance": "DERIVED",
                             "basis": "Available stock / 28-day mean demand below prototype 10-day threshold",
                             "days_of_cover": item["days_of_cover"], "evidence": evidence,
                             "explanation": "Available stock provides less than 10 days of cover."})
            if unmet.get(mid, 0) > 0:
                rows.append({"event_id": f"SHORT-{mid}", "event_type": "MATERIAL_SHORTAGE",
                             "material_id": mid, "unmet_kg": unmet[mid], "status": "DERIVED_ALERT",
                             "provenance": "DERIVED", "basis": "Recorded unmet demand in the last 28 calendar days",
                             "explanation": "Recorded requirements exceeded issued quantity.", "evidence": evidence})
            if counts.get(mid) == 1:
                rows.append({"event_id": f"SOURCE-{mid}", "event_type": "SINGLE_LISTED_SOURCE",
                             "material_id": mid, "status": "DERIVED_ALERT", "provenance": "DERIVED",
                             "basis": "Master listings", "explanation": "Only one supplier is listed; qualification is unknown.",
                             "evidence": [{"type": "material_supplier_listing", "id": str(mid)}]})
            if mid in lead and item["days_of_cover"] is not None and item["days_of_cover"] < lead[mid]:
                rows.append({"event_id": f"LEAD-{mid}", "event_type": "LEAD_TIME_RISK", "material_id": mid,
                             "status": "DERIVED_ALERT", "provenance": "DERIVED", "days_of_cover": item["days_of_cover"],
                             "nominal_lead_days": lead[mid], "basis": "Minimum listed nominal lead time",
                             "explanation": "Available cover is shorter than the minimum unverified listed lead time.",
                             "evidence": evidence + [{"type": "supplier_material_terms", "id": str(mid)}]})
        for ship in self.table(version, "shipments") or []:
            planned, actual = ship.get("planned_arrival_date"), ship.get("actual_arrival_date")
            if planned and actual and actual > planned:
                rows.append({"event_id": f"DELAY-{ship['shipment_id']}", "event_type": "SHIPMENT_DELAY",
                             "shipment_id": ship["shipment_id"], "planned_date": planned, "actual_date": actual,
                             "status": "HISTORICAL", "provenance": "DERIVED", "basis": "Actual arrival after plan",
                             "explanation": "Recorded arrival occurred after the planned date.",
                             "evidence": [{"type": "shipment", "id": ship["shipment_id"]}]})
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
        _, snapshot = self.intelligence.snapshot(version)
        terms = self.table(version, "supplier_material_terms")
        history = self.table(version, "supplier_qualifications")
        by_supplier = {r["supplier_id"]: r for r in terms or [] if r["material_id"] == material_id}
        candidates = []
        for source in sources.get(material_id, []):
            term = by_supplier.get(source["supplier_id"], {})
            qualification = qualification_at(history, source["supplier_id"], material_id, snapshot)
            candidates.append({"supplier_id": source["supplier_id"], "qualification_status": qualification["status"],
                "compatible": qualification["compatible"], "lot_size_kg": term.get("lot_size_kg"), "moq_kg": term.get("moq_kg"),
                "capacity_kg": term.get("monthly_capacity_kg"), "unit_price_inr": term.get("unit_price_inr"),
                "lead_time_days": term.get("lead_time_days")})
        return procurement_candidates(required_kg, deadline_days, candidates)
