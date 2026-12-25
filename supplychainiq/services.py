"""Deterministic business views over the repository."""
from datetime import date, timedelta
from typing import NamedTuple
from .db.repository import SnapshotRepository
from .inventory import InventoryPosition, reorder_point
from .forecasting import evaluate
from .db.ingest import VERSION


# The frozen historical generator omits zero-demand rows by design.
HISTORICAL_DEMAND_START = date(2024, 1, 1)
HISTORICAL_DEMAND_END = date(2026, 12, 23)


class DemandPoint(NamedTuple):
    date: date
    demand_kg: float


class DatasetUnavailable(LookupError):
    pass


class IntelligenceService:
    def __init__(self, repository: SnapshotRepository):
        self.repository = repository

    def snapshot(self, version: str, requested: date | None = None):
        dataset = self.repository.dataset(version)
        if not dataset:
            raise DatasetUnavailable("Dataset version not found")
        as_of = requested or dataset.snapshot_date
        if as_of != dataset.snapshot_date and not self.repository.has_snapshot(version, as_of):
            raise DatasetUnavailable("No inventory snapshot for the requested date")
        return dataset, as_of

    def inventory(self, version: str, window: int = 28, requested: date | None = None):
        _, as_of = self.snapshot(version, requested)
        result = []
        for row, description, category, cost, demand, observed in self.repository.inventory(version,as_of,window):
            sparse_window = (version == VERSION and as_of <= HISTORICAL_DEMAND_END and
                             as_of - timedelta(days=window-1) >= HISTORICAL_DEMAND_START)
            daily = ((demand or 0) / window if sparse_window else
                     demand / window if demand is not None and observed == window else None)
            available = row.on_hand_kg - row.reserved_kg
            stock_valid = row.on_hand_kg >= 0 and 0 <= row.reserved_kg <= row.on_hand_kg
            position = InventoryPosition(row.on_hand_kg,row.reserved_kg,row.inbound_kg) if stock_valid else None
            cover = position.days_of_cover(daily) if position and daily is not None else None
            known_position = (position.position - row.backorders_kg
                              if position and row.backorders_kg is not None and
                              row.inbound_basis == "SIMULATED_CONFIRMED" else None)
            result.append({"material_id":row.material_id,"description":description,"category":category,
                           "on_hand_kg":row.on_hand_kg,"reserved_kg":row.reserved_kg,
                           "available_kg":available,"inbound_kg":row.inbound_kg,
                           "inbound_basis":row.inbound_basis,"backorders_kg":row.backorders_kg,
                           "inventory_position_kg":known_position,"daily_demand_kg":daily,
                           "days_of_cover":cover,"cover_state":"NEGATIVE_STOCK" if not stock_valid else
                           "INSUFFICIENT_DATA" if daily is None else "NO_DEMAND" if cover is None else
                           "LOW_COVER" if cover < 10 else "COVERED",
                           "estimated_value_inr":row.on_hand_kg*cost,"provenance":row.provenance})
        return as_of, result

    def suppliers(self, version: str):
        _, as_of = self.snapshot(version)
        rows = []
        for supplier, pairs, receipts, ontime, received, rejected in self.repository.suppliers(version,as_of):
            rows.append({"supplier_id":supplier.supplier_id,"name":supplier.name,"listed_materials":pairs or 0,
                         "qualification_status":"UNKNOWN","receipts":receipts,
                         "on_time_pct":100*ontime/receipts if receipts and ontime is not None else None,
                         "rejected_pct":100*rejected/received if received else None,
                         "identity_provenance":"REAL_MASTER","performance_provenance":"SYNTHETIC_OPERATIONAL"})
        return as_of, rows

    def dashboard(self, version: str, window: int):
        snapshot, inventory = self.inventory(version, window)
        _, suppliers = self.suppliers(version)
        counts = self.repository.listed_source_counts()
        receipts = sum(r["receipts"] or 0 for r in suppliers)
        known_ontime = all(r["on_time_pct"] is not None for r in suppliers if r["receipts"])
        ontime = sum((r["receipts"] or 0) * (r["on_time_pct"] or 0) / 100 for r in suppliers)
        return {"dataset_version": version, "snapshot_date": snapshot, "provenance": "SYNTHETIC_OPERATIONAL",
                "materials": len(inventory), "suppliers": len(suppliers),
                "listed_pairs": sum(r["listed_materials"] for r in suppliers),
                "single_listed_materials": sum(count == 1 for _, count in counts),
                "low_cover_materials": sum(r["cover_state"] == "LOW_COVER" for r in inventory),
                "zero_on_hand_materials": sum(r["on_hand_kg"] == 0 for r in inventory),
                "inventory_value_inr": sum(r["estimated_value_inr"] for r in inventory),
                "on_time_receipts_pct": 100 * ontime / receipts if receipts and known_ontime else None,
                "cover_window_days": window}

    def inventory_policy(self, version, material_id, window, lead_time_days, review_period_days, safety_stock_kg):
        snapshot, rows = self.inventory(version, window)
        row = next((r for r in rows if r["material_id"] == material_id), None)
        if row is None:
            raise DatasetUnavailable("Material snapshot not found")
        daily = row["daily_demand_kg"]
        point = (reorder_point(lead_time_days, daily, safety_stock_kg, review_period_days)
                 if daily is not None else None)
        position = row["inventory_position_kg"]
        return {"dataset_version": version, "snapshot_date": snapshot, "material_id": material_id,
                "provenance": "DERIVED", "policy_status": "UNAPPROVED_PROTOTYPE", "window_days": window,
                "daily_demand_kg": daily, "lead_time_days": lead_time_days, "review_period_days": review_period_days,
                "safety_stock_kg": safety_stock_kg, "reorder_point_kg": point, "inventory_position_kg": position,
                "status": "INSUFFICIENT_DATA" if point is None else "UNVERIFIED" if position is None else
                          "REORDER_REVIEW" if position < point else "COVERED"}

    def materials(self, version: str, window: int = 28):
        snapshot, inventory = self.inventory(version, window)
        sources = {}
        for material_id, supplier_id, name in self.repository.material_sources():
            sources.setdefault(material_id, []).append({
                "supplier_id": supplier_id, "name": name, "qualification_status": "UNKNOWN",
                "provenance": "REAL_MASTER"})
        rows = []
        for item in inventory:
            listed = sources.get(item["material_id"], [])
            rows.append({**item, "listed_supplier_count": len(listed), "qualified_supplier_count": None,
                         "dependency_status": "SINGLE_LISTED" if len(listed) == 1 else
                         "MULTIPLE_LISTED" if listed else "NO_LISTED_SOURCE",
                         "identity_provenance": "REAL_MASTER"})
        return snapshot, rows, sources

    def demand(self, version: str, material_id: int):
        snapshot, inventory = self.inventory(version)
        item = next((r for r in inventory if r["material_id"] == material_id), None)
        if item is None:
            raise DatasetUnavailable("Material snapshot not found")
        history = self.repository.demand_history(version, material_id, snapshot)
        if version == VERSION and HISTORICAL_DEMAND_START <= snapshot <= HISTORICAL_DEMAND_END:
            by_date = {r.date: r.demand_kg for r in history}
            history = [DemandPoint(HISTORICAL_DEMAND_START + timedelta(days=i),
                                   by_date.get(HISTORICAL_DEMAND_START + timedelta(days=i), 0))
                       for i in range((snapshot - HISTORICAL_DEMAND_START).days + 1)]
        # Gaps are unknown, so they cannot be silently converted to zero demand.
        contiguous = bool(history) and history[-1].date == snapshot and all(
            (b.date-a.date).days == 1 for a, b in zip(history, history[1:]))
        forecast = evaluate([r.demand_kg for r in history]) if contiguous else {"status": "INSUFFICIENT_DATA",
                                                                                 "reason": "Missing daily observations"}
        return snapshot, history, forecast
