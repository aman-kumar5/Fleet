"""Read queries for the validated snapshot foundation."""
from datetime import date, timedelta
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from .models import (DatasetArtifact, DatasetRecord, Material, Supplier, MaterialSupplier, MaterialAttribute,
                     InventorySnapshot, DemandDaily, SupplierPerformance)


class SnapshotRepository:
    def __init__(self, session: Session):
        self.session = session

    def dataset(self, version: str):
        return self.session.get(DatasetRecord, version)

    def has_snapshot(self, version: str, as_of: date):
        return self.session.execute(select(InventorySnapshot.material_id).where(
            InventorySnapshot.dataset_version == version, InventorySnapshot.snapshot_date == as_of).limit(1)).first() is not None

    def inventory(self, version: str, as_of: date, window: int):
        start = as_of - timedelta(days=window-1)
        demand = (select(DemandDaily.material_id, func.sum(DemandDaily.demand_kg).label("total"),
                         func.count().label("observed"))
                  .where(DemandDaily.dataset_version == version, DemandDaily.date >= start, DemandDaily.date <= as_of)
                  .group_by(DemandDaily.material_id).subquery())
        query = (select(InventorySnapshot, Material.description, MaterialAttribute.category,
                        MaterialAttribute.standard_cost_inr, demand.c.total, demand.c.observed, MaterialAttribute.unit)
                 .join(Material, Material.material_id == InventorySnapshot.material_id)
                 .join(MaterialAttribute, (MaterialAttribute.material_id == InventorySnapshot.material_id) &
                       (MaterialAttribute.dataset_version == InventorySnapshot.dataset_version))
                 .outerjoin(demand, demand.c.material_id == InventorySnapshot.material_id)
                 .where(InventorySnapshot.dataset_version == version, InventorySnapshot.snapshot_date == as_of))
        return self.session.execute(query).all()

    def suppliers(self, version: str, as_of: date):
        counts = (select(MaterialSupplier.supplier_id,func.count().label("pairs"))
                  .group_by(MaterialSupplier.supplier_id).subquery())
        performance = (select(SupplierPerformance.supplier_id,
                              func.sum(SupplierPerformance.receipts).label("receipts"),
                              func.sum(SupplierPerformance.on_time_receipts).label("ontime"),
                              func.sum(SupplierPerformance.received_kg).label("received"),
                              func.sum(SupplierPerformance.rejected_kg).label("rejected"))
                       .where(SupplierPerformance.dataset_version == version,
                              SupplierPerformance.month >= date(as_of.year,1,1),
                              SupplierPerformance.month <= as_of)
                       .group_by(SupplierPerformance.supplier_id).subquery())
        return self.session.execute(
            select(Supplier,counts.c.pairs,performance.c.receipts,performance.c.ontime,
                   performance.c.received,performance.c.rejected)
            .outerjoin(counts,counts.c.supplier_id == Supplier.supplier_id)
            .outerjoin(performance,performance.c.supplier_id == Supplier.supplier_id)
        ).all()

    def supplier_materials(self, supplier_id: int):
        return self.session.execute(
            select(Material.material_id,Material.description).join(
                MaterialSupplier, MaterialSupplier.material_id == Material.material_id)
            .where(MaterialSupplier.supplier_id == supplier_id).order_by(Material.material_id)
        ).all()

    def material_sources(self):
        return self.session.execute(
            select(MaterialSupplier.material_id, Supplier.supplier_id, Supplier.name)
            .join(Supplier, Supplier.supplier_id == MaterialSupplier.supplier_id)
            .order_by(MaterialSupplier.material_id, Supplier.supplier_id)
        ).all()

    def listed_source_counts(self):
        return self.session.execute(select(MaterialSupplier.material_id, func.count())
                                    .group_by(MaterialSupplier.material_id)).all()

    def unmet_by_material(self, version, start, end):
        return dict(self.session.execute(select(DemandDaily.material_id, func.sum(DemandDaily.unmet_kg))
            .where(DemandDaily.dataset_version == version, DemandDaily.date >= start, DemandDaily.date <= end)
            .group_by(DemandDaily.material_id)).all())

    def artifact_rows(self, version: str, table: str):
        return self.session.scalars(select(DatasetArtifact.payload).where(
            DatasetArtifact.dataset_version == version, DatasetArtifact.table_name == table
        ).order_by(DatasetArtifact.row_number)).all()

    def demand_history(self, version: str, material_id: int, as_of: date):
        return self.session.execute(select(DemandDaily.date, DemandDaily.demand_kg).where(
            DemandDaily.dataset_version == version, DemandDaily.material_id == material_id,
            DemandDaily.date <= as_of).order_by(DemandDaily.date)).all()

    def datasets(self):
        return self.session.scalars(select(DatasetRecord).order_by(DatasetRecord.version)).all()
