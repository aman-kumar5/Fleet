from datetime import date
from enum import IntEnum
from typing import Annotated, Literal
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from pydantic import BaseModel
from .api_contracts import ResponseMetadata
from sqlalchemy.orm import Session
from .db.ingest import VERSION
from .db.repository import SnapshotRepository
from .db.session import DatabaseNotConfigured, get_session
from .services import DatasetUnavailable, IntelligenceService
from .forecasting import MODELS
from .scoring import ScoreWeights
from .operations import OperationsService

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
    receipts: int | None
    on_time_pct: float | None
    rejected_pct: float | None
    identity_provenance: str
    performance_provenance: str


class InventoryPage(ResponseMetadata):
    dataset_version: str
    snapshot_date: date
    window_days: int
    demand_basis: str = "CALENDAR_DAYS"
    stock_basis: str = "AVAILABLE"
    provenance: str = "SYNTHETIC_OPERATIONAL"
    total: int
    limit: int
    offset: int
    items: list[InventoryItem]


class SupplierPage(ResponseMetadata):
    dataset_version: str
    snapshot_date: date
    performance_period: str
    provenance: str = "MIXED_MASTER_AND_SYNTHETIC_OPERATIONAL"
    total: int
    limit: int
    offset: int
    items: list[SupplierItem]


class MaterialReference(BaseModel):
    material_id: int
    description: str


class SupplierDetail(ResponseMetadata):
    dataset_version: str
    snapshot_date: date
    supplier: SupplierItem
    listed_materials: list[MaterialReference]


class InventoryDetail(InventoryItem, ResponseMetadata):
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
    unit: str
    replenishment_risk: str
    listed_supplier_count: int
    qualified_supplier_count: int | None
    dependency_status: Literal["SINGLE_LISTED", "MULTIPLE_LISTED", "NO_LISTED_SOURCE"]
    identity_provenance: str


class MaterialPage(ResponseMetadata):
    dataset_version: str
    snapshot_date: date
    window_days: int
    provenance: str = "MIXED_MASTER_AND_SYNTHETIC_OPERATIONAL"
    total: int
    limit: int
    offset: int
    items: list[MaterialItem]


class MaterialDetail(MaterialItem, ResponseMetadata):
    dataset_version: str
    snapshot_date: date
    window_days: int


class MaterialSources(ResponseMetadata):
    dataset_version: str
    snapshot_date: date
    material_id: int
    items: list[MaterialSource]


class MaterialDependency(ResponseMetadata):
    dataset_version: str
    snapshot_date: date
    material_id: int
    listed_supplier_count: int
    qualified_supplier_count: int | None
    dependency_status: str
    calculation_basis: str = "MASTER_LISTINGS_ONLY"


class Dashboard(ResponseMetadata):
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
    return JSONResponse(status_code=404,content={"detail":str(exc), "code":"DATASET_OR_SNAPSHOT_NOT_FOUND"})


@app.exception_handler(DatabaseNotConfigured)
async def no_database(_request: Request, exc: DatabaseNotConfigured):
    return JSONResponse(status_code=503,content={"detail":str(exc), "code":"DATABASE_NOT_CONFIGURED"})


@app.exception_handler(StarletteHTTPException)
async def http_error(_request: Request, exc: StarletteHTTPException):
    code = {404: "NOT_FOUND", 422: "INVALID_REQUEST", 503: "UNAVAILABLE"}.get(exc.status_code, "HTTP_ERROR")
    return JSONResponse(status_code=exc.status_code, headers=exc.headers,
                        content={"detail": str(exc.detail), "code": code})


@app.exception_handler(RequestValidationError)
async def validation_error(_request: Request, exc: RequestValidationError):
    fields = [{"location": list(error["loc"]), "message": error["msg"], "type": error["type"]}
              for error in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": "Request validation failed",
                                                  "code": "INVALID_REQUEST", "fields": fields})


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
            "total":len(rows),"limit":limit,"offset":offset,"items":rows[offset:offset+limit]}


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
            "total":len(rows),"limit":limit,"offset":offset,"items":rows[offset:offset+limit]}


@app.get("/api/v1/suppliers/{supplier_id}", response_model=SupplierDetail)
def supplier_detail(supplier_id: int, svc: Service, dataset_version: Version = VERSION):
    snapshot, rows = svc.suppliers(dataset_version)
    item = next((r for r in rows if r["supplier_id"] == supplier_id),None)
    if item is None:
        raise HTTPException(404,"Supplier not found")
    materials = svc.repository.supplier_materials(supplier_id)
    return {"dataset_version":dataset_version,"snapshot_date":snapshot,"supplier":item,
            "listed_materials":[{"material_id":m.material_id,"description":m.description} for m in materials]}


class SupplierScoreView(ResponseMetadata):
    dataset_version: str
    snapshot_date: date
    supplier_id: int
    provenance: str
    components: dict[str, float | None]
    weights: dict[str, float]
    evidence_coverage: float
    score: float | None
    status: str
    qualification_status: str
    basis: str
    sourcing_eligible: bool
    qualification_history: list[dict] | None
    missing_components: list[str]
    evidence_basis: dict[str, str | int]


@app.get("/api/v1/suppliers/{supplier_id}/score", response_model=SupplierScoreView)
def supplier_score_detail(supplier_id: int, svc: Service, dataset_version: Version = VERSION,
                          delivery_weight: Annotated[float, Query(ge=0, le=1)] = .30,
                          quality_weight: Annotated[float, Query(ge=0, le=1)] = .25,
                          price_weight: Annotated[float, Query(ge=0, le=1)] = .25,
                          lead_weight: Annotated[float, Query(ge=0, le=1)] = .10,
                          capacity_weight: Annotated[float, Query(ge=0, le=1)] = .10):
    snapshot, rows = svc.suppliers(dataset_version)
    profile = next((r for r in rows if r["supplier_id"] == supplier_id), None)
    if profile is None:
        raise HTTPException(404, "Supplier not found")
    weights = ScoreWeights(delivery_weight, quality_weight, price_weight, lead_weight, capacity_weight)
    try:
        score = OperationsService(svc).supplier_score(dataset_version, supplier_id, profile, weights)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return {"dataset_version": dataset_version, "snapshot_date": snapshot, "supplier_id": supplier_id,
            "provenance": "DERIVED", **score}


class InventoryPolicyView(ResponseMetadata):
    dataset_version: str
    snapshot_date: date
    material_id: int
    provenance: str
    policy_status: str
    window_days: int
    daily_demand_kg: float | None
    lead_time_days: float | None
    review_period_days: float
    safety_stock_kg: float
    reorder_point_kg: float | None
    inventory_position_kg: float | None
    status: str
    moq_kg: float | None
    lot_size_kg: float | None
    unrounded_order_kg: float | None
    suggested_order_kg: float | None
    calculation_basis: str


@app.get("/api/v1/inventory/{material_id}/policy", response_model=InventoryPolicyView)
def inventory_policy(material_id: int, svc: Service,
                     review_period_days: Annotated[float, Query(ge=0)],
                     safety_stock_kg: Annotated[float, Query(ge=0)],
                     lead_time_days: Annotated[float | None, Query(ge=0)] = None,
                     moq_kg: Annotated[float | None, Query(ge=0)] = None,
                     lot_size_kg: Annotated[float | None, Query(gt=0)] = None,
                     dataset_version: Version = VERSION, window_days: Window = 28):
    try:
        return svc.inventory_policy(dataset_version, material_id, window_days, lead_time_days,
                                    review_period_days, safety_stock_kg, moq_kg, lot_size_kg)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@app.get("/api/v1/dashboard", response_model=Dashboard)
def dashboard(svc: Service, dataset_version: Version = VERSION, window_days: Window = 28):
    return svc.dashboard(dataset_version, window_days)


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
            "total": len(rows), "limit": limit, "offset": offset, "items": rows[offset:offset+limit]}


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
            "listed_supplier_count": row["listed_supplier_count"], "qualified_supplier_count": row["qualified_supplier_count"],
            "dependency_status": row["dependency_status"]}


class DemandObservation(BaseModel):
    date: date
    demand_kg: float


class DemandPage(ResponseMetadata):
    dataset_version: str
    snapshot_date: date
    material_id: int
    provenance: str = "SYNTHETIC_OPERATIONAL"
    history: list[DemandObservation]


class ForecastResult(ResponseMetadata):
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
    baseline_model: str | None = None
    baseline_comparison: dict[str, float | None] | None = None


class DemandModelsView(ResponseMetadata):
    models: list[str]
    model_version: str
    validation: str
    horizon_days: int
    status: str
    lightgbm: str


@app.get("/api/v1/demand/models", response_model=DemandModelsView)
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
