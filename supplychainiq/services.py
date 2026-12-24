"""Deterministic business views over the repository."""
from datetime import date
from .db.repository import SnapshotRepository
from .inventory import InventoryPosition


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
        if as_of != dataset.snapshot_date:
            raise DatasetUnavailable("No inventory snapshot for the requested date")
        return dataset, as_of

    def inventory(self, version: str, window: int = 28, requested: date | None = None):
        _, as_of = self.snapshot(version, requested)
        result = []
        for row, description, category, cost, demand in self.repository.inventory(version,as_of,window):
            position = InventoryPosition(row.on_hand_kg,row.reserved_kg,row.inbound_kg)
            daily = (demand or 0) / window
            cover = position.days_of_cover(daily)
            known_position = (position.position - row.backorders_kg
                              if row.backorders_kg is not None and row.inbound_basis == "SIMULATED_CONFIRMED" else None)
            result.append({"material_id":row.material_id,"description":description,"category":category,
                           "on_hand_kg":row.on_hand_kg,"reserved_kg":row.reserved_kg,
                           "available_kg":position.available,"inbound_kg":row.inbound_kg,
                           "inbound_basis":row.inbound_basis,"backorders_kg":row.backorders_kg,
                           "inventory_position_kg":known_position,"daily_demand_kg":daily,
                           "days_of_cover":cover,"cover_state":"NO_DEMAND" if cover is None else
                           "LOW_COVER" if cover < 10 else "COVERED",
                           "estimated_value_inr":row.on_hand_kg*cost,"provenance":row.provenance})
        return as_of, result

    def suppliers(self, version: str):
        _, as_of = self.snapshot(version)
        rows = []
        for supplier, pairs, receipts, ontime, received, rejected in self.repository.suppliers(version,as_of):
            rows.append({"supplier_id":supplier.supplier_id,"name":supplier.name,"listed_materials":pairs or 0,
                         "qualification_status":"UNKNOWN","receipts":receipts or 0,
                         "on_time_pct":100*ontime/receipts if receipts else None,
                         "rejected_pct":100*rejected/received if received else None,
                         "identity_provenance":"REAL_MASTER","performance_provenance":"SYNTHETIC_OPERATIONAL"})
        return as_of, rows
