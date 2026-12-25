from datetime import date
from enum import IntEnum
from typing import Annotated, Literal
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session
from .db.ingest import VERSION
from .db.repository import SnapshotRepository
from .db.session import DatabaseNotConfigured, get_session
from .services import DatasetUnavailable, IntelligenceService
from .forecasting import MODELS
from .scoring import supplier_score
from .inventory import reorder_point

app = FastAPI(title="SupplyChainIQ", version="0.1.0")


class InventoryItem(BaseModel):
    material_id: int
    description: str
    category: str
    on_hand_kg: float
    reserved_kg: float
    available_kg: float
    inbound_kg: float
    inbound_basis: str
    backorders_kg: float | None
    inventory_position_kg: float | None
    daily_demand_kg: float | None
    days_of_cover: float | None
    cover_state: Literal["NO_DEMAND","LOW_COVER","COVERED","INSUFFICIENT_DATA","NEGATIVE_STOCK"]
    estimated_value_inr: float
    provenance: str


class SupplierItem(BaseModel):
    supplier_id: int
    name: str
    listed_materials: int
    qualification_status: str
    receipts: int
    on_time_pct: float | None
    rejected_pct: float | None
    identity_provenance: str
    performance_provenance: str


class InventoryPage(BaseModel):
    dataset_version: str
    snapshot_date: date
    window_days: int
    demand_basis: str = "CALENDAR_DAYS"
    stock_basis: str = "AVAILABLE"
    total: int
    items: list[InventoryItem]


class SupplierPage(BaseModel):
    dataset_version: str
    snapshot_date: date
    performance_period: str
    total: int
    items: list[SupplierItem]


class MaterialReference(BaseModel):
    material_id: int
    description: str


class SupplierDetail(BaseModel):
    dataset_version: str
    snapshot_date: date
    supplier: SupplierItem
    listed_materials: list[MaterialReference]


class InventoryDetail(InventoryItem):
    dataset_version: str
    snapshot_date: date
    window_days: int
    demand_basis: str = "CALENDAR_DAYS"
    stock_basis: str = "AVAILABLE"


class MaterialSource(BaseModel):
    supplier_id: int
    name: str
    qualification_status: str
    provenance: str


class MaterialItem(InventoryItem):
    listed_supplier_count: int
    qualified_supplier_count: int | None
    dependency_status: Literal["SINGLE_LISTED", "MULTIPLE_LISTED", "NO_LISTED_SOURCE"]
    identity_provenance: str


class MaterialPage(BaseModel):
    dataset_version: str
    snapshot_date: date
    window_days: int
    total: int
    items: list[MaterialItem]


class MaterialDetail(MaterialItem):
    dataset_version: str
    snapshot_date: date
    window_days: int


class MaterialSources(BaseModel):
    dataset_version: str
    snapshot_date: date
    material_id: int
    items: list[MaterialSource]


class MaterialDependency(BaseModel):
    dataset_version: str
    snapshot_date: date
    material_id: int
    listed_supplier_count: int
    qualified_supplier_count: int | None
    dependency_status: str
    calculation_basis: str = "MASTER_LISTINGS_ONLY"


class Dashboard(BaseModel):
    dataset_version: str
    snapshot_date: date
    provenance: str
    materials: int
    suppliers: int
    listed_pairs: int
    single_listed_materials: int
    low_cover_materials: int
    zero_on_hand_materials: int
    inventory_value_inr: float
    on_time_receipts_pct: float | None
    cover_window_days: int


def service(session: Annotated[Session, Depends(get_session)]):
    return IntelligenceService(SnapshotRepository(session))


Service = Annotated[IntelligenceService, Depends(service)]
Version = Annotated[str, Query(min_length=1)] 
class Window(IntEnum):
    DAYS_7 = 7
    DAYS_28 = 28
    DAYS_56 = 56
Limit = Annotated[int, Query(ge=1,le=200)]
Offset = Annotated[int, Query(ge=0)]


@app.exception_handler(DatasetUnavailable)
async def unavailable(_request: Request, exc: DatasetUnavailable):
    return JSONResponse(status_code=404,content={"detail":str(exc)})


@app.exception_handler(DatabaseNotConfigured)
async def no_database(_request: Request, exc: DatabaseNotConfigured):
    return JSONResponse(status_code=503,content={"detail":str(exc)})


@app.get("/health")
def health():
    return {"status":"ok"}


@app.get("/api/v1/inventory", response_model=InventoryPage)
def inventory(svc: Service, dataset_version: Version = VERSION, window_days: Window = 28,
              as_of: date | None = None, q: str = "", state: str | None = None,
              sort: Literal["material_id","cover","value"] = "material_id",
              descending: bool = False, limit: Limit = 50, offset: Offset = 0):
    snapshot, rows = svc.inventory(dataset_version,window_days,as_of)
    if state and state not in {"NO_DEMAND","LOW_COVER","COVERED","INSUFFICIENT_DATA","NEGATIVE_STOCK"}:
        raise HTTPException(422,"Unknown cover state")
    rows = [r for r in rows if (not state or r["cover_state"] == state) and
            (not q or q.casefold() in r["description"].casefold() or q in str(r["material_id"]))]
    key = {"material_id":"material_id","cover":"days_of_cover","value":"estimated_value_inr"}[sort]
    known = [r for r in rows if r[key] is not None]
    unknown = [r for r in rows if r[key] is None]
    rows = sorted(known,key=lambda r:r[key],reverse=descending) + unknown
    return {"dataset_version":dataset_version,"snapshot_date":snapshot,"window_days":window_days,
            "total":len(rows),"items":rows[offset:offset+limit]}


@app.get("/api/v1/inventory/{material_id}", response_model=InventoryDetail)
def inventory_detail(material_id: int, svc: Service, dataset_version: Version = VERSION, window_days: Window = 28):
    snapshot, rows = svc.inventory(dataset_version,window_days)
    for row in rows:
        if row["material_id"] == material_id:
            return {**row,"dataset_version":dataset_version,"snapshot_date":snapshot,"window_days":window_days}
    raise HTTPException(404,"Material snapshot not found")


@app.get("/api/v1/suppliers", response_model=SupplierPage)
def suppliers(svc: Service, dataset_version: Version = VERSION, q: str = "",
              sort: Literal["supplier_id","name","on_time"] = "supplier_id",
              descending: bool = False, limit: Limit = 50, offset: Offset = 0):
    snapshot, rows = svc.suppliers(dataset_version)
    rows = [r for r in rows if not q or q.casefold() in r["name"].casefold() or q in str(r["supplier_id"])]
    key = {"supplier_id":"supplier_id","name":"name","on_time":"on_time_pct"}[sort]
    rows = sorted([r for r in rows if r[key] is not None],key=lambda r:r[key],reverse=descending) + [
        r for r in rows if r[key] is None]
    return {"dataset_version":dataset_version,"snapshot_date":snapshot,
            "performance_period":f"{snapshot.year}-01-01/{snapshot.isoformat()}",
            "total":len(rows),"items":rows[offset:offset+limit]}


@app.get("/api/v1/suppliers/{supplier_id}", response_model=SupplierDetail)
def supplier_detail(supplier_id: int, svc: Service, dataset_version: Version = VERSION):
    snapshot, rows = svc.suppliers(dataset_version)
    item = next((r for r in rows if r["supplier_id"] == supplier_id),None)
    if item is None:
        raise HTTPException(404,"Supplier not found")
    materials = svc.repository.supplier_materials(supplier_id)
    return {"dataset_version":dataset_version,"snapshot_date":snapshot,"supplier":item,
            "listed_materials":[{"material_id":m.material_id,"description":m.description} for m in materials]}


@app.get("/api/v1/suppliers/{supplier_id}/score")
def supplier_score_detail(supplier_id: int, svc: Service, dataset_version: Version = VERSION):
    snapshot, rows = svc.suppliers(dataset_version)
    profile = next((r for r in rows if r["supplier_id"] == supplier_id), None)
    if profile is None:
        raise HTTPException(404, "Supplier not found")
    return {"dataset_version": dataset_version, "snapshot_date": snapshot, "supplier_id": supplier_id,
            "provenance": "DERIVED", **supplier_score(profile)}


@app.get("/api/v1/inventory/{material_id}/policy")
def inventory_policy(material_id: int, svc: Service, lead_time_days: Annotated[float, Query(ge=0)],
                     review_period_days: Annotated[float, Query(ge=0)],
                     safety_stock_kg: Annotated[float, Query(ge=0)],
                     dataset_version: Version = VERSION, window_days: Window = 28):
    snapshot, rows = svc.inventory(dataset_version, window_days)
    row = next((r for r in rows if r["material_id"] == material_id), None)
    if row is None:
        raise HTTPException(404, "Material snapshot not found")
    point = (reorder_point(lead_time_days, row["daily_demand_kg"], safety_stock_kg, review_period_days)
             if row["daily_demand_kg"] is not None else None)
    return {"dataset_version": dataset_version, "snapshot_date": snapshot, "material_id": material_id,
            "provenance": "DERIVED", "policy_status": "UNAPPROVED_PROTOTYPE", "window_days": window_days,
            "daily_demand_kg": row["daily_demand_kg"], "lead_time_days": lead_time_days,
            "review_period_days": review_period_days, "safety_stock_kg": safety_stock_kg,
            "reorder_point_kg": point, "inventory_position_kg": row["inventory_position_kg"],
            "status": "INSUFFICIENT_DATA" if point is None else
                      "UNVERIFIED" if row["inventory_position_kg"] is None else
                      "REORDER_REVIEW" if row["inventory_position_kg"] < point else "COVERED"}


@app.get("/api/v1/dashboard", response_model=Dashboard)
def dashboard(svc: Service, dataset_version: Version = VERSION, window_days: Window = 28):
    snapshot, inventory_rows = svc.inventory(dataset_version,window_days)
    _, supplier_rows = svc.suppliers(dataset_version)
    pair_count = sum(r["listed_materials"] for r in supplier_rows)
    # Count relationships by material without assuming supplier qualification.
    from collections import Counter
    from .db.models import MaterialSupplier
    from sqlalchemy import select
    counts = Counter(svc.repository.session.scalars(select(MaterialSupplier.material_id)).all())
    receipts = sum(r["receipts"] for r in supplier_rows)
    ontime = sum(r["receipts"]*(r["on_time_pct"] or 0)/100 for r in supplier_rows)
    known_ontime = all(r["on_time_pct"] is not None for r in supplier_rows if r["receipts"])
    return {"dataset_version":dataset_version,"snapshot_date":snapshot,"provenance":"SYNTHETIC_OPERATIONAL",
            "materials":len(inventory_rows),"suppliers":len(supplier_rows),"listed_pairs":pair_count,
            "single_listed_materials":sum(n == 1 for n in counts.values()),
            "low_cover_materials":sum(r["cover_state"] == "LOW_COVER" for r in inventory_rows),
            "zero_on_hand_materials":sum(r["on_hand_kg"] == 0 for r in inventory_rows),
            "inventory_value_inr":sum(r["estimated_value_inr"] for r in inventory_rows),
            "on_time_receipts_pct":100*ontime/receipts if receipts and known_ontime else None,"cover_window_days":window_days}


@app.get("/api/v1/materials", response_model=MaterialPage)
def materials(svc: Service, dataset_version: Version = VERSION, window_days: Window = 28,
              q: str = "", dependency: Literal["SINGLE_LISTED", "MULTIPLE_LISTED", "NO_LISTED_SOURCE"] | None = None,
              sort: Literal["material_id", "description", "listed_supplier_count"] = "material_id",
              descending: bool = False, limit: Limit = 50, offset: Offset = 0):
    snapshot, rows, _ = svc.materials(dataset_version, window_days)
    rows = [r for r in rows if (not dependency or r["dependency_status"] == dependency) and
            (not q or q.casefold() in r["description"].casefold() or q in str(r["material_id"]))]
    rows.sort(key=lambda r: r[sort], reverse=descending)
    return {"dataset_version": dataset_version, "snapshot_date": snapshot, "window_days": window_days,
            "total": len(rows), "items": rows[offset:offset+limit]}


def material_record(svc, version, material_id, window=28):
    snapshot, rows, sources = svc.materials(version, window)
    row = next((r for r in rows if r["material_id"] == material_id), None)
    if row is None:
        raise HTTPException(404, "Material not found")
    return snapshot, row, sources.get(material_id, [])


@app.get("/api/v1/materials/{material_id}", response_model=MaterialDetail)
def material_detail(material_id: int, svc: Service, dataset_version: Version = VERSION, window_days: Window = 28):
    snapshot, row, _ = material_record(svc, dataset_version, material_id, window_days)
    return {**row, "dataset_version": dataset_version, "snapshot_date": snapshot, "window_days": window_days}


@app.get("/api/v1/materials/{material_id}/suppliers", response_model=MaterialSources)
def material_suppliers(material_id: int, svc: Service, dataset_version: Version = VERSION):
    snapshot, _, sources = material_record(svc, dataset_version, material_id)
    return {"dataset_version": dataset_version, "snapshot_date": snapshot, "material_id": material_id, "items": sources}


@app.get("/api/v1/materials/{material_id}/dependency", response_model=MaterialDependency)
def material_dependency(material_id: int, svc: Service, dataset_version: Version = VERSION):
    snapshot, row, _ = material_record(svc, dataset_version, material_id)
    return {"dataset_version": dataset_version, "snapshot_date": snapshot, "material_id": material_id,
            "listed_supplier_count": row["listed_supplier_count"], "qualified_supplier_count": None,
            "dependency_status": row["dependency_status"]}


class DemandObservation(BaseModel):
    date: date
    demand_kg: float


class DemandPage(BaseModel):
    dataset_version: str
    snapshot_date: date
    material_id: int
    provenance: str = "SYNTHETIC_OPERATIONAL"
    history: list[DemandObservation]


class ForecastResult(BaseModel):
    dataset_version: str
    snapshot_date: date
    material_id: int
    provenance: str = "DERIVED"
    horizon_days: int = 91
    status: str
    classification: str | None = None
    selected_model: str | None = None
    model_version: str | None = None
    selection_metric: str | None = None
    validation: str | None = None
    metrics: dict[str, dict[str, float | None]] | None = None
    forecast: list[float] | None = None
    reason: str | None = None
    required_days: int | None = None
    observed_days: int | None = None


@app.get("/api/v1/demand/models")
def demand_models():
    return {"models": list(MODELS), "model_version": "prototype-statistical-1",
            "validation": "3 chronological 7-day holdouts", "horizon_days": 91,
            "status": "EVALUATED_PER_MATERIAL", "lightgbm": "NOT_IMPLEMENTED"}


@app.get("/api/v1/demand/{material_id}", response_model=DemandPage)
def demand_detail(material_id: int, svc: Service, dataset_version: Version = VERSION):
    snapshot, history, _ = svc.demand(dataset_version, material_id)
    return {"dataset_version": dataset_version, "snapshot_date": snapshot, "material_id": material_id,
            "history": [{"date": r.date, "demand_kg": r.demand_kg} for r in history[-90:]]}


@app.get("/api/v1/demand/{material_id}/forecast", response_model=ForecastResult)
def demand_forecast(material_id: int, svc: Service, dataset_version: Version = VERSION):
    snapshot, _, forecast = svc.demand(dataset_version, material_id)
    return {"dataset_version": dataset_version, "snapshot_date": snapshot, "material_id": material_id, **forecast}


from .operations_api import router as operations_router

app.include_router(operations_router)
