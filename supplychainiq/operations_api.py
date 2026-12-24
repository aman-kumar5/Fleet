"""Typed read-only endpoints for imported operational evidence."""
from datetime import date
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
from .db.models import AssistantSession
from sqlalchemy import select

router = APIRouter(prefix="/api/v1")


def operations(session: Annotated[Session, Depends(get_session)]):
    return OperationsService(IntelligenceService(SnapshotRepository(session)))


Ops = Annotated[OperationsService, Depends(operations)]
Limit = Annotated[int, Query(ge=1, le=200)]
Offset = Annotated[int, Query(ge=0)]
Version = Annotated[str, Query(min_length=1)]


class EvidencePage(BaseModel):
    dataset_version: str
    snapshot_date: str
    provenance: str = "SYNTHETIC_OPERATIONAL"
    status: str
    total: int
    items: list[dict]


def page(ops, version, rows, key, q, descending, limit, offset):
    _, snapshot = ops.intelligence.snapshot(version)
    status = "NOT_AVAILABLE" if rows is None else "AVAILABLE"
    items = [r for r in (rows or []) if not q or q.casefold() in str(r).casefold()]
    items.sort(key=lambda r: str(r.get(key, "")), reverse=descending)
    return {"dataset_version": version, "snapshot_date": snapshot.isoformat(), "status": status,
            "total": len(items), "items": items[offset:offset+limit]}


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
                limit: Limit = 50, offset: Offset = 0):
    return page(ops, dataset_version, ops.orders(dataset_version), "po_id", q, descending, limit, offset)


@router.get("/procurement/recommendations")
def recommendations(ops: Ops, dataset_version: Version = VERSION, material_id: int | None = None,
                    required_kg: Annotated[float | None, Query(gt=0)] = None,
                    deadline_days: Annotated[int | None, Query(ge=0)] = None):
    if material_id is None or required_kg is None or deadline_days is None:
        return {"dataset_version": dataset_version, **ops.recommendation(dataset_version)}
    try:
        return {"dataset_version": dataset_version, "provenance": "OPTIMIZATION_OUTPUT",
                **ops.recommend_material(dataset_version, material_id, required_kg, deadline_days)}
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.get("/procurement/{order_id}")
def order_detail(order_id: str, ops: Ops, dataset_version: Version = VERSION):
    result = detail(ops, dataset_version, ops.orders(dataset_version), "po_id", order_id)
    result["lines"] = [r for r in ops.orders(dataset_version) if r["po_id"] == order_id]
    return result


@router.get("/quality")
def quality(ops: Ops, dataset_version: Version = VERSION):
    _, snapshot = ops.intelligence.snapshot(dataset_version)
    rows = ops.quality(dataset_version)
    inspected = sum(r["inspected_kg"] for r in rows or [])
    rejected = sum(r["rejected_kg"] for r in rows or [])
    return {"dataset_version": dataset_version, "snapshot_date": snapshot, "provenance": "DERIVED",
            "status": "NOT_AVAILABLE" if rows is None else "AVAILABLE",
            "basis": "SIMULATED_RECEIPTS" if dataset_version != VERSION else "SYNTHETIC_INSPECTIONS",
            "inspected_kg": inspected if rows is not None else None,
            "rejected_kg": rejected if rows is not None else None,
            "rejected_pct": 100*rejected/inspected if inspected else None}


@router.get("/quality/inspections", response_model=EvidencePage)
def inspections(ops: Ops, dataset_version: Version = VERSION, q: str = "", descending: bool = False,
                limit: Limit = 50, offset: Offset = 0):
    rows = ops.quality(dataset_version) if dataset_version == VERSION else None
    return page(ops, dataset_version, rows, "inspection_id", q, descending, limit, offset)


@router.get("/quality/suppliers/{supplier_id}")
def supplier_quality(supplier_id: int, ops: Ops, dataset_version: Version = VERSION):
    _, snapshot = ops.intelligence.snapshot(dataset_version)
    rows = ops.quality(dataset_version)
    filtered = [r for r in rows or [] if r["supplier_id"] == supplier_id]
    return {"dataset_version": dataset_version, "snapshot_date": snapshot, "supplier_id": supplier_id,
            "status": "AVAILABLE" if filtered else "INSUFFICIENT_DATA", "provenance": "DERIVED",
            "inspected_kg": sum(r["inspected_kg"] for r in filtered) if filtered else None,
            "rejected_kg": sum(r["rejected_kg"] for r in filtered) if filtered else None}


@router.get("/fleet", response_model=EvidencePage)
def fleet(ops: Ops, dataset_version: Version = VERSION, q: str = "", descending: bool = False,
          limit: Limit = 50, offset: Offset = 0):
    return page(ops, dataset_version, ops.fleet(dataset_version), "vehicle_id",
                q, descending, limit, offset)


@router.get("/fleet/trips", response_model=EvidencePage)
def trips(ops: Ops, dataset_version: Version = VERSION, q: str = "", descending: bool = False,
          limit: Limit = 50, offset: Offset = 0):
    return page(ops, dataset_version, ops.table(dataset_version, "vehicle_trips"), "trip_id",
                q, descending, limit, offset)


@router.get("/fleet/{vehicle_id}")
def vehicle(vehicle_id: str, ops: Ops, dataset_version: Version = VERSION):
    return detail(ops, dataset_version, ops.fleet(dataset_version), "vehicle_id", vehicle_id)


@router.get("/routes", response_model=EvidencePage)
def routes(ops: Ops, dataset_version: Version = VERSION, q: str = "", descending: bool = False,
           limit: Limit = 50, offset: Offset = 0):
    return page(ops, dataset_version, ops.table(dataset_version, "routes"), "route_id",
                q, descending, limit, offset)


@router.get("/locations", response_model=EvidencePage)
def locations(ops: Ops, dataset_version: Version = VERSION, q: str = "", descending: bool = False,
              limit: Limit = 50, offset: Offset = 0):
    return page(ops, dataset_version, ops.table(dataset_version, "locations"), "location_id",
                q, descending, limit, offset)


@router.get("/routes/optimization")
def route_optimization(ops: Ops, route_id: str, shipment_kg: Annotated[float, Query(gt=0)],
                       departure_date: date, dataset_version: Version = VERSION):
    routes = ops.table(dataset_version, "routes")
    vehicles = ops.table(dataset_version, "vehicles")
    trips = ops.table(dataset_version, "vehicle_trips")
    if routes is None or vehicles is None or trips is None or dataset_version != VERSION:
        return {"dataset_version": dataset_version, "status": "NOT_AVAILABLE",
                "reason": "Lane and vehicle history are required for this calculation"}
    route = next((r for r in routes if r["route_id"] == route_id), None)
    if route is None:
        raise HTTPException(404, "Route not found")
    return {"dataset_version": dataset_version, "route_id": route_id,
            **optimize_single_lane(route, shipment_kg, departure_date.isoformat(), vehicles, trips)}


@router.get("/routes/{route_id}")
def route_detail(route_id: str, ops: Ops, dataset_version: Version = VERSION):
    return detail(ops, dataset_version, ops.table(dataset_version, "routes"), "route_id", route_id)


@router.get("/shipments", response_model=EvidencePage)
def shipments(ops: Ops, dataset_version: Version = VERSION, q: str = "", descending: bool = False,
              limit: Limit = 50, offset: Offset = 0):
    return page(ops, dataset_version, ops.shipments(dataset_version), "shipment_id",
                q, descending, limit, offset)


@router.get("/shipments/{shipment_id}/events", response_model=EvidencePage)
def shipment_events(shipment_id: str, ops: Ops, dataset_version: Version = VERSION,
                    limit: Limit = 50, offset: Offset = 0):
    if not any(r["shipment_id"] == shipment_id for r in ops.shipments(dataset_version) or []):
        raise HTTPException(404, "Shipment not found")
    result = page(ops, dataset_version, ops.shipment_events(dataset_version, shipment_id),
                  "event_date", "", False, limit, offset)
    return result


@router.get("/shipments/{shipment_id}")
def shipment_detail(shipment_id: str, ops: Ops, dataset_version: Version = VERSION):
    return detail(ops, dataset_version, ops.shipments(dataset_version), "shipment_id", shipment_id)


@router.get("/disruptions", response_model=EvidencePage)
def disruptions(ops: Ops, dataset_version: Version = VERSION, q: str = "", descending: bool = False,
                limit: Limit = 50, offset: Offset = 0):
    return page(ops, dataset_version, ops.disruptions(dataset_version), "event_id",
                q, descending, limit, offset)


@router.get("/disruptions/{event_id}")
def disruption_detail(event_id: str, ops: Ops, dataset_version: Version = VERSION):
    return detail(ops, dataset_version, ops.disruptions(dataset_version), "event_id", event_id)


@router.get("/monitoring/datasets")
def datasets(ops: Ops):
    return {"items": [{"dataset_version": d.version, "snapshot_date": d.snapshot_date,
                       "created_at": d.created_at, "details": d.details or {}}
                      for d in ops.repo.datasets()]}


@router.get("/monitoring/validation")
def validation(ops: Ops, dataset_version: Version = VERSION):
    dataset, snapshot = ops.intelligence.snapshot(dataset_version)
    details = dataset.details or {}
    return {"dataset_version": dataset_version, "snapshot_date": snapshot,
            "validation_status": details.get("validation_status", "UNVERIFIED"),
            "reconciliation_status": details.get("reconciliation_status", "UNVERIFIED"),
            "checks": details.get("checks", []), "source_hashes": dataset.source_hashes}


@router.get("/monitoring/models")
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


def run_view(row):
    return {"run_id": row.run_id, "created_at": row.created_at, "configuration": row.configuration,
            "source_hashes": row.source_hashes, "results": row.results}


@router.post("/simulations")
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


@router.get("/simulations")
def simulations(session: Annotated[Session, Depends(get_session)]):
    return {"items": [run_view(row) for row in list_runs(session)]}


@router.get("/simulations/{run_id}")
def simulation_detail(run_id: str, session: Annotated[Session, Depends(get_session)]):
    row = session.get(SimulationRun, run_id)
    if row is None:
        raise HTTPException(404, "Scenario run not found")
    return run_view(row)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    dataset_version: str = VERSION
    session_id: str | None = None


@router.post("/assistant/chat")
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


@router.get("/assistant/sessions")
def assistant_sessions(session: Annotated[Session, Depends(get_session)]):
    rows = session.scalars(select(AssistantSession).order_by(AssistantSession.created_at.desc()).limit(100)).all()
    return {"items": [{"session_id": r.session_id, "created_at": r.created_at,
                       "turn_count": len(r.turns)} for r in rows]}


@router.get("/assistant/sessions/{session_id}")
def assistant_session(session_id: str, session: Annotated[Session, Depends(get_session)]):
    row = session.get(AssistantSession, session_id)
    if row is None:
        raise HTTPException(404, "Conversation not found")
    return {"session_id": row.session_id, "created_at": row.created_at, "turns": row.turns}
