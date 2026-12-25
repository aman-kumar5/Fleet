from datetime import date, datetime, timezone
from sqlalchemy import BigInteger, Date, DateTime, Float, ForeignKey, ForeignKeyConstraint, Index, Integer, JSON, String, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class DatasetRecord(Base):
    __tablename__ = "dataset_registry"
    __table_args__ = {"schema":"governance"}
    version: Mapped[str] = mapped_column(String(80), primary_key=True)
    snapshot_date: Mapped[date] = mapped_column(Date)
    source_hashes: Mapped[dict] = mapped_column(JSON)
    mode: Mapped[str] = mapped_column(String(20), default="UNKNOWN", server_default=text("'UNKNOWN'"))
    run_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    generator_version: Mapped[str | None] = mapped_column(String(40), nullable=True)
    seed: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    validation_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    reconciliation_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    details: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class DatasetArtifact(Base):
    """Preserved generated rows, with typed projections for supported queries."""
    __tablename__ = "dataset_artifact_rows"
    __table_args__ = {"schema": "governance"}
    dataset_version: Mapped[str] = mapped_column(ForeignKey("governance.dataset_registry.version"), primary_key=True)
    table_name: Mapped[str] = mapped_column(String(80), primary_key=True)
    row_number: Mapped[int] = mapped_column(Integer, primary_key=True)
    payload: Mapped[dict] = mapped_column(JSON)


class SimulationRun(Base):
    __tablename__ = "scenario_runs"
    __table_args__ = {"schema": "simulation"}
    run_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    configuration: Mapped[dict] = mapped_column(JSON)
    source_hashes: Mapped[dict] = mapped_column(JSON)
    results: Mapped[dict] = mapped_column(JSON)


class AssistantSession(Base):
    __tablename__ = "sessions"
    __table_args__ = {"schema": "assistant"}
    session_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    turns: Mapped[list] = mapped_column(JSON, default=list)


class Material(Base):
    __tablename__ = "materials"
    __table_args__ = {"schema":"master"}
    material_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    description: Mapped[str] = mapped_column(String(512))


class Supplier(Base):
    __tablename__ = "suppliers"
    __table_args__ = {"schema":"master"}
    supplier_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    name: Mapped[str] = mapped_column(String(512))


class MaterialSupplier(Base):
    __tablename__ = "material_suppliers"
    __table_args__ = {"schema":"master"}
    material_id: Mapped[int] = mapped_column(ForeignKey("master.materials.material_id"), primary_key=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("master.suppliers.supplier_id"), primary_key=True)


class MaterialAttribute(Base):
    __tablename__ = "material_attributes"
    __table_args__ = {"schema":"master"}
    dataset_version: Mapped[str] = mapped_column(ForeignKey("governance.dataset_registry.version"), primary_key=True)
    material_id: Mapped[int] = mapped_column(ForeignKey("master.materials.material_id"), primary_key=True)
    category: Mapped[str] = mapped_column(String(80))
    unit: Mapped[str] = mapped_column(String(16))
    standard_cost_inr: Mapped[float] = mapped_column(Float)


class InventorySnapshot(Base):
    __tablename__ = "inventory_snapshots"
    __table_args__ = (Index("ix_inventory_material_date","material_id","snapshot_date"), {"schema":"inventory"})
    dataset_version: Mapped[str] = mapped_column(ForeignKey("governance.dataset_registry.version"), primary_key=True)
    material_id: Mapped[int] = mapped_column(ForeignKey("master.materials.material_id"), primary_key=True)
    snapshot_date: Mapped[date] = mapped_column(Date, primary_key=True)
    on_hand_kg: Mapped[float] = mapped_column(Float)
    reserved_kg: Mapped[float] = mapped_column(Float)
    inbound_kg: Mapped[float] = mapped_column(Float)
    inbound_basis: Mapped[str] = mapped_column(String(40))
    backorders_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    provenance: Mapped[str] = mapped_column(String(40))


class DemandDaily(Base):
    __tablename__ = "material_consumption"
    __table_args__ = (Index("ix_demand_material_date","material_id","date"), {"schema":"inventory"})
    dataset_version: Mapped[str] = mapped_column(ForeignKey("governance.dataset_registry.version"), primary_key=True)
    material_id: Mapped[int] = mapped_column(ForeignKey("master.materials.material_id"), primary_key=True)
    date: Mapped[date] = mapped_column(Date, primary_key=True)
    demand_kg: Mapped[float] = mapped_column(Float)
    issued_kg: Mapped[float] = mapped_column(Float)
    unmet_kg: Mapped[float] = mapped_column(Float)


class SupplierPerformance(Base):
    __tablename__ = "supplier_performance"
    __table_args__ = (Index("ix_supplier_performance_date","supplier_id","month"), {"schema":"intelligence"})
    dataset_version: Mapped[str] = mapped_column(ForeignKey("governance.dataset_registry.version"), primary_key=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("master.suppliers.supplier_id"), primary_key=True)
    month: Mapped[date] = mapped_column(Date, primary_key=True)
    receipts: Mapped[int] = mapped_column(Integer)
    on_time_receipts: Mapped[int | None] = mapped_column(Integer, nullable=True)
    received_kg: Mapped[float] = mapped_column(Float)
    rejected_kg: Mapped[float] = mapped_column(Float)
