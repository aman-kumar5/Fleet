"""Typed read-only endpoints for imported operational evidence."""
from datetime import date
from datetime import datetime
from typing import Any
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .db.ingest import VERSION
from .db.repository import SnapshotRepository
from .db.session import get_session
from .forecasting import MODELS
from .operations import OperationsService
from .services import IntelligenceService
from .db.models import SimulationRun
from .generation.config import GenerationConfig
from .simulations import list_runs, run_scenario
from .optimization import optimize_single_lane
from .assistant import OllamaUnavailable, chat
from .api_contracts import EvidenceDetail, EvidencePage, ResponseMetadata, evidence_page
from .db.models import AssistantSession
from sqlalchemy import select

router = APIRouter(prefix="/api/v1")


def operations(session: Annotated[Session, Depends(get_session)]):
    return OperationsService(IntelligenceService(SnapshotRepository(session)))


Ops = Annotated[OperationsService, Depends(operations)]
Limit = Annotated[int, Query(ge=1, le=200)]
Offset = Annotated[int, Query(ge=0)]
Version = Annotated[str, Query(min_length=1)]


SORT_FIELDS = {
    "po_id": ("order_date", "ordered_kg", "supplier_id"),
    "inspection_id": ("date", "rejected_kg", "supplier_id"),
    "vehicle_id": ("trip_count", "utilization_pct"),
    "trip_id": ("dispatch_date", "load_kg"),
    "route_id": ("est_road_km", "est_drive_days"),
    "location_id": ("name",),
    "shipment_id": ("dispatch_date", "qty_kg"),
    "event_id": ("start_date", "event_type"),
    "event_date": ("event_type",),
}


def page(ops, version, rows, key, q, descending, limit, offset, sort=None):
    _, snapshot = ops.intelligence.snapshot(version)
    return evidence_page(version, snapshot, rows, key, q, descending, limit, offset,
                         sort, SORT_FIELDS.get(key, ()))


def detail(ops, version, rows, key, value):
    _, snapshot = ops.intelligence.snapshot(version)
    if rows is None:
        raise HTTPException(404, "Evidence not available for this dataset")
    item = next((r for r in rows if str(r.get(key)) == value), None)
    if item is None:
        raise HTTPException(404, "Record not found")
    return {"dataset_version": version, "snapshot_date": snapshot.isoformat(),
            "provenance": "SYNTHETIC_OPERATIONAL", "item": item}


@router.get("/procurement", response_model=EvidencePage)
def procurement(ops: Ops, dataset_version: Version = VERSION, q: str = "", descending: bool = False,
                limit: Limit = 50, offset: Offset = 0, sort: str | None = None):
    return page(ops, dataset_version, ops.orders(dataset_version), "po_id", q, descending, limit, offset, sort)


class RecommendationView(ResponseMetadata):
    dataset_version: str
    status: str
    provenance: str
    approval_required: bool
    reason: str | None = None
    recommendations: list[dict[str, Any]] | None = None
    recommendation: dict[str, Any] | None = None
    alternatives: list[dict[str, Any]] | None = None
    rejected: list[dict[str, Any]] | None = None
    selection_reason: str | None = None
    required_kg: float | None = None
    inventory_position_kg: float | None = None
    calculation_basis: str | None = None


@router.get("/procurement/recommendations", response_model=RecommendationView)
def recommendations(ops: Ops, dataset_version: Version = VERSION, material_id: int | None = None,
                    required_kg: Annotated[float | None, Query(gt=0)] = None,
                    target_stock_kg: Annotated[float | None, Query(ge=0)] = None,
                    deadline_days: Annotated[int | None, Query(ge=0)] = None):
    if all(value is None for value in (material_id, required_kg, target_stock_kg, deadline_days)):
        return {"dataset_version": dataset_version, **ops.recommendation(dataset_version)}
    if material_id is None or deadline_days is None or (required_kg is None) == (target_stock_kg is None):
        raise HTTPException(422, "Supply material_id, deadline_days and either required_kg or target_stock_kg")
    position = None
    basis = "User-supplied requirement"
    if target_stock_kg is not None:
        _, inventory = ops.intelligence.inventory(dataset_version)
        item = next((r for r in inventory if r["material_id"] == material_id), None)
        if item is None:
            raise HTTPException(404, "Material not found")
        position = item["inventory_position_kg"]
        basis = "Target stock minus verified inventory position"
        if position is None or target_stock_kg <= position:
            return {"dataset_version": dataset_version, "provenance": "DERIVED",
                    "status": "UNVERIFIED" if position is None else "NO_ORDER_REQUIRED",
                    "approval_required": True, "inventory_position_kg": position, "calculation_basis": basis}
        required_kg = target_stock_kg - position
    try:
        return {"dataset_version": dataset_version, "provenance": "OPTIMIZATION_OUTPUT",
                "required_kg": required_kg, "inventory_position_kg": position, "calculation_basis": basis,
                **ops.recommend_material(dataset_version, material_id, required_kg, deadline_days)}
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.get("/procurement/{order_id}", response_model=EvidenceDetail)
def order_detail(order_id: str, ops: Ops, dataset_version: Version = VERSION):
    result = detail(ops, dataset_version, ops.orders(dataset_version), "po_id", order_id)
    result["lines"] = [r for r in ops.orders(dataset_version) if r["po_id"] == order_id]
    return result


class QualitySummary(ResponseMetadata):
    dataset_version: str
    snapshot_date: date
    provenance: str
    status: str
    basis: str
    inspected_kg: float | None
    rejected_kg: float | None
    rejected_pct: float | None
    accepted_kg: float | None
    partial_rejections: int | None
    trends: list[dict[str, Any]]
    receipt_outcomes: dict[str, Any] | None


class SupplierQuality(ResponseMetadata):
    dataset_version: str
    snapshot_date: date
    supplier_id: int
    status: str
    provenance: str
    inspected_kg: float | None
    rejected_kg: float | None
    accepted_kg: float | None
    rejected_pct: float | None
    partial_rejections: int | None
    trends: list[dict[str, Any]]


@router.get("/quality", response_model=QualitySummary)
def quality(ops: Ops, dataset_version: Version = VERSION):
    _, snapshot = ops.intelligence.snapshot(dataset_version)
    return {"dataset_version": dataset_version, "snapshot_date": snapshot, "provenance": "DERIVED",
            "basis": "SYNTHETIC_INSPECTIONS", **ops.quality_summary(dataset_version),
            "receipt_outcomes": ops.receipt_quality(dataset_version)}


@router.get("/quality/inspections", response_model=EvidencePage)
def inspections(ops: Ops, dataset_version: Version = VERSION, q: str = "", descending: bool = False,
                limit: Limit = 50, offset: Offset = 0, sort: str | None = None):
    rows = ops.quality(dataset_version) if dataset_version == VERSION else None
    return page(ops, dataset_version, rows, "inspection_id", q, descending, limit, offset, sort)


@router.get("/quality/suppliers/{supplier_id}", response_model=SupplierQuality)
def supplier_quality(supplier_id: int, ops: Ops, dataset_version: Version = VERSION):
    _, snapshot = ops.intelligence.snapshot(dataset_version)
    return {"dataset_version": dataset_version, "snapshot_date": snapshot, "supplier_id": supplier_id,
            "provenance": "DERIVED", **ops.quality_summary(dataset_version, supplier_id)}


@router.get("/fleet", response_model=EvidencePage)
def fleet(ops: Ops, dataset_version: Version = VERSION, q: str = "", descending: bool = False,
          limit: Limit = 50, offset: Offset = 0, sort: str | None = None):
    return page(ops, dataset_version, ops.fleet(dataset_version), "vehicle_id",
                q, descending, limit, offset, sort)


@router.get("/fleet/trips", response_model=EvidencePage)
def trips(ops: Ops, dataset_version: Version = VERSION, q: str = "", descending: bool = False,
          limit: Limit = 50, offset: Offset = 0, sort: str | None = None):
    return page(ops, dataset_version, ops.table(dataset_version, "vehicle_trips"), "trip_id",
                q, descending, limit, offset, sort)


class FleetSummary(ResponseMetadata):
    dataset_version: str
    snapshot_date: date
    provenance: str = "SYNTHETIC_OPERATIONAL"
    status: str
    vehicle_count: int | None
    available_count: int | None = None
    trip_count: int | None = None
    utilization_pct: float | None = None
    empty_capacity_kg: float | None = None
    vehicle_classes: list[str] = []
    basis: str | None = None


@router.get("/fleet/summary", response_model=FleetSummary)
def fleet_summary(ops: Ops, dataset_version: Version = VERSION):
    _, snapshot = ops.intelligence.snapshot(dataset_version)
    return {"dataset_version": dataset_version, "snapshot_date": snapshot, **ops.fleet_summary(dataset_version)}


@router.get("/fleet/{vehicle_id}", response_model=EvidenceDetail)
def vehicle(vehicle_id: str, ops: Ops, dataset_version: Version = VERSION):
    return detail(ops, dataset_version, ops.fleet(dataset_version), "vehicle_id", vehicle_id)


@router.get("/routes", response_model=EvidencePage)
def routes(ops: Ops, dataset_version: Version = VERSION, q: str = "", descending: bool = False,
           limit: Limit = 50, offset: Offset = 0, sort: str | None = None):
    return page(ops, dataset_version, ops.table(dataset_version, "routes"), "route_id",
                q, descending, limit, offset, sort)


@router.get("/locations", response_model=EvidencePage)
def locations(ops: Ops, dataset_version: Version = VERSION, q: str = "", descending: bool = False,
              limit: Limit = 50, offset: Offset = 0, sort: str | None = None):
    return page(ops, dataset_version, ops.table(dataset_version, "locations"), "location_id",
                q, descending, limit, offset, sort)


class RouteOptimizationView(ResponseMetadata):
    dataset_version: str
    status: str
    route_id: str | None = None
    reason: str | None = None
    assignment: dict[str, Any] | None = None
    alternatives: list[dict[str, Any]] | None = None
    rejected: list[dict[str, Any]] | None = None
    estimated_km: float | None = None
    basis: str | None = None
    provenance: str | None = None
    distance_basis: str | None = None
    baseline_assignment: dict[str, Any] | None = None
    constraint_violations: list[dict[str, Any]] | None = None
    travel_assumptions: dict[str, Any] | None = None


@router.get("/routes/optimization", response_model=RouteOptimizationView)
def route_optimization(ops: Ops, route_id: str, shipment_kg: Annotated[float, Query(gt=0)],
                       departure_date: date, dataset_version: Version = VERSION,
                       deadline_days: Annotated[float | None, Query(ge=0)] = None,
                       traffic_multiplier: Annotated[float, Query(gt=0, le=10)] = 1,
                       weather_delay_days: Annotated[float, Query(ge=0, le=30)] = 0):
    routes = ops.table(dataset_version, "routes")
    vehicles = ops.table(dataset_version, "vehicles")
    trips = ops.table(dataset_version, "vehicle_trips")
    if routes is None or vehicles is None or trips is None or dataset_version != VERSION:
        return {"dataset_version": dataset_version, "status": "NOT_AVAILABLE",
                "reason": "Lane and vehicle history are required for this calculation"}
    route = next((r for r in routes if r["route_id"] == route_id), None)
    if route is None:
        raise HTTPException(404, "Route not found")
    try:
        result = optimize_single_lane(route, shipment_kg, departure_date.isoformat(), vehicles, trips,
                                      deadline_days, traffic_multiplier, weather_delay_days)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return {"dataset_version": dataset_version, "route_id": route_id, **result}


@router.get("/routes/{route_id}", response_model=EvidenceDetail)
def route_detail(route_id: str, ops: Ops, dataset_version: Version = VERSION):
    return detail(ops, dataset_version, ops.table(dataset_version, "routes"), "route_id", route_id)


@router.get("/shipments", response_model=EvidencePage)
def shipments(ops: Ops, dataset_version: Version = VERSION, q: str = "", descending: bool = False,
              limit: Limit = 50, offset: Offset = 0, sort: str | None = None):
    return page(ops, dataset_version, ops.shipments(dataset_version), "shipment_id",
                q, descending, limit, offset, sort)


@router.get("/shipments/{shipment_id}/events", response_model=EvidencePage)
def shipment_events(shipment_id: str, ops: Ops, dataset_version: Version = VERSION,
                    limit: Limit = 50, offset: Offset = 0):
    if not any(r["shipment_id"] == shipment_id for r in ops.shipments(dataset_version) or []):
        raise HTTPException(404, "Shipment not found")
    result = page(ops, dataset_version, ops.shipment_events(dataset_version, shipment_id),
                  "event_date", "", False, limit, offset)
    return result


@router.get("/shipments/{shipment_id}", response_model=EvidenceDetail)
def shipment_detail(shipment_id: str, ops: Ops, dataset_version: Version = VERSION):
    result = detail(ops, dataset_version, ops.shipments(dataset_version), "shipment_id", shipment_id)
    result["item"]["tracking"] = ops.shipment_profile(dataset_version, result["item"])
    return result


@router.get("/disruptions", response_model=EvidencePage)
def disruptions(ops: Ops, dataset_version: Version = VERSION, q: str = "", descending: bool = False,
                limit: Limit = 50, offset: Offset = 0, sort: str | None = None):
    return page(ops, dataset_version, ops.disruptions(dataset_version), "event_id",
                q, descending, limit, offset, sort)


@router.get("/disruptions/{event_id}", response_model=EvidenceDetail)
def disruption_detail(event_id: str, ops: Ops, dataset_version: Version = VERSION):
    return detail(ops, dataset_version, ops.disruptions(dataset_version), "event_id", event_id)


class DatasetView(ResponseMetadata):
    dataset_version: str
    snapshot_date: date
    created_at: datetime
    details: dict[str, Any]


class DatasetList(ResponseMetadata):
    items: list[DatasetView]


class ValidationView(ResponseMetadata):
    dataset_version: str
    snapshot_date: date
    validation_status: str
    reconciliation_status: str
    checks: list[dict[str, Any]]
    source_hashes: dict[str, str]


@router.get("/monitoring/datasets", response_model=DatasetList)
def datasets(ops: Ops):
    return {"items": [{"dataset_version": d.version, "snapshot_date": d.snapshot_date,
                       "created_at": d.created_at, "details": d.details or {}}
                      for d in ops.repo.datasets()]}


@router.get("/monitoring/validation", response_model=ValidationView)
def validation(ops: Ops, dataset_version: Version = VERSION):
    dataset, snapshot = ops.intelligence.snapshot(dataset_version)
    details = dataset.details or {}
    return {"dataset_version": dataset_version, "snapshot_date": snapshot,
            "validation_status": dataset.validation_status or details.get("validation_status", "UNVERIFIED"),
            "reconciliation_status": dataset.reconciliation_status or details.get("reconciliation_status", "UNVERIFIED"),
            "checks": details.get("checks", []), "source_hashes": dataset.source_hashes}


class ModelMonitoringView(ResponseMetadata):
    status: str
    models: list[str]
    model_version: str
    persisted_evaluations: bool


@router.get("/monitoring/models", response_model=ModelMonitoringView)
def model_monitoring():
    return {"status": "EVALUATED_ON_DEMAND", "models": list(MODELS),
            "model_version": "prototype-statistical-1", "persisted_evaluations": False}


class ScenarioRequest(BaseModel):
    scenario: str
    seed: int = 42
    start: str = "2026-10-01"
    end: str = "2026-12-23"
    supplier_id: int | None = None
    disruption_days: int = Field(default=14, ge=1, le=90)
    demand_growth: float = Field(default=.18, ge=0, le=1)
    extra_transit_days: int = Field(default=5, ge=1, le=90)
    capacity_reduction: float = Field(default=.30, ge=0, le=1)


class SimulationView(ResponseMetadata):
    run_id: str
    created_at: datetime
    configuration: dict[str, Any]
    source_hashes: dict[str, str]
    results: dict[str, Any]


class SimulationList(ResponseMetadata):
    items: list[SimulationView]


def run_view(row, summary=False):
    results = row.results
    if summary:
        results = {k: v for k, v in results.items() if k != "affected_materials"}
        for key in ("baseline", "scenario"):
            results[key] = {k: v for k, v in results[key].items() if k != "materials"}
    return {"run_id": row.run_id, "created_at": row.created_at, "configuration": row.configuration,
            "source_hashes": row.source_hashes, "results": results}


@router.post("/simulations", response_model=SimulationView)
def simulate_scenario(request: ScenarioRequest, session: Annotated[Session, Depends(get_session)]):
    try:
        config = GenerationConfig(**request.model_dump())
        if (date.fromisoformat(config.end) - date.fromisoformat(config.start)).days > 90:
            raise ValueError("Prototype scenario period must not exceed 90 days")
        with session.begin():
            row = run_scenario(session, config)
            result = run_view(row)
        return result
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/simulations", response_model=SimulationList)
def simulations(session: Annotated[Session, Depends(get_session)], summary: bool = False):
    return {"items": [run_view(row, summary) for row in list_runs(session)]}


@router.get("/simulations/{run_id}", response_model=SimulationView)
def simulation_detail(run_id: str, session: Annotated[Session, Depends(get_session)]):
    row = session.get(SimulationRun, run_id)
    if row is None:
        raise HTTPException(404, "Scenario run not found")
    return run_view(row)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    dataset_version: str = VERSION
    session_id: str | None = None


class ChatResponse(ResponseMetadata):
    session_id: str
    question: str
    answer: str
    evidence: list[dict[str, Any]]
    model: str
    status: str


class SessionSummary(ResponseMetadata):
    session_id: str
    created_at: datetime
    turn_count: int


class SessionList(ResponseMetadata):
    items: list[SessionSummary]


class SessionDetail(ResponseMetadata):
    session_id: str
    created_at: datetime
    turns: list[dict[str, Any]]


@router.post("/assistant/chat", response_model=ChatResponse)
def assistant_chat(request: ChatRequest, session: Annotated[Session, Depends(get_session)]):
    from .services import DatasetUnavailable
    try:
        result = chat(session, IntelligenceService(SnapshotRepository(session)), request.dataset_version,
                      request.message, request.session_id)
        session.commit()
        return result
    except OllamaUnavailable as exc:
        session.rollback()
        raise HTTPException(503, str(exc)) from exc
    except DatasetUnavailable:
        session.rollback()
        raise
    except ValueError as exc:
        session.rollback()
        raise HTTPException(404 if request.session_id else 422, str(exc)) from exc


@router.get("/assistant/sessions", response_model=SessionList)
def assistant_sessions(session: Annotated[Session, Depends(get_session)]):
    rows = session.scalars(select(AssistantSession).order_by(AssistantSession.created_at.desc()).limit(100)).all()
    return {"items": [{"session_id": r.session_id, "created_at": r.created_at,
                       "turn_count": len(r.turns)} for r in rows]}


@router.get("/assistant/sessions/{session_id}", response_model=SessionDetail)
def assistant_session(session_id: str, session: Annotated[Session, Depends(get_session)]):
    row = session.get(AssistantSession, session_id)
    if row is None:
        raise HTTPException(404, "Conversation not found")
    return {"session_id": row.session_id, "created_at": row.created_at, "turns": row.turns}
