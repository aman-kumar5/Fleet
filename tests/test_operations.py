from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from supplychainiq.api import app
from supplychainiq.db.ingest import ingest
from supplychainiq.db.ingest_evidence import ingest_evidence
from supplychainiq.db.models import Base
from supplychainiq.db.session import get_session
from supplychainiq.forecasting import classify, evaluate


def test_forecast_splits_and_missing_history():
    assert evaluate([1] * 20)["status"] == "INSUFFICIENT_DATA"
    result = evaluate([float(i % 7 + 1) for i in range(70)])
    assert result["selected_model"] == "SEASONAL_NAIVE"
    assert len(result["forecast"]) == 91
    assert result["metrics"]["SEASONAL_NAIVE"]["mae"] == 0
    assert classify([0, 0, 0]) == "NO_DEMAND"


def test_evidence_endpoints():
    engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False},
        execution_options={"schema_translate_map": {s: None for s in ("master", "inventory", "intelligence", "governance", "simulation", "assistant")}})
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as session, session.begin():
            ingest(session)
            assert ingest_evidence(session)["status"] == "INSERTED"
        with Session(engine) as session, session.begin():
            assert ingest_evidence(session)["status"] == "SKIPPED"

        def session_dependency():
            with Session(engine) as session:
                yield session

        app.dependency_overrides[get_session] = session_dependency
        with TestClient(app) as client:
            for path in ("/procurement", "/quality/inspections", "/fleet", "/fleet/trips", "/routes",
                         "/shipments", "/disruptions"):
                response = client.get("/api/v1" + path, params={"limit": 2})
                assert response.status_code == 200, response.text
                assert response.json()["total"] > 0
                assert len(response.json()["items"]) == 2
            assert client.get("/api/v1/quality").json()["inspected_kg"] > 0
            assert client.get("/api/v1/procurement/recommendations").json()["status"] == "NOT_QUALIFIED"
            assert client.get("/api/v1/demand/1340890/forecast").json()["status"] == "AVAILABLE"
            assert client.get("/api/v1/monitoring/datasets").json()["items"]
            ship = client.get("/api/v1/shipments", params={"limit": 1}).json()["items"][0]["shipment_id"]
            assert client.get(f"/api/v1/shipments/{ship}/events").status_code == 200
            assert client.get("/api/v1/fleet/missing").status_code == 404
            assert client.post("/api/v1/simulations", json={"scenario": "UNKNOWN"}).status_code == 422
            assert client.get("/api/v1/simulations").json()["items"] == []
            assert client.get("/api/v1/suppliers/193269/score").json()["sourcing_eligible"] is False
            policy = client.get("/api/v1/inventory/1340890/policy", params={
                "lead_time_days": 7, "review_period_days": 7, "safety_stock_kg": 100}).json()
            assert policy["status"] == "UNVERIFIED"
            route = client.get("/api/v1/routes", params={"limit": 1}).json()["items"][0]["route_id"]
            optimized = client.get("/api/v1/routes/optimization", params={
                "route_id": route, "shipment_kg": 100, "departure_date": "2026-12-23"})
            assert optimized.status_code == 200, optimized.text
            assert optimized.json()["status"] in {"AVAILABLE", "NO_FEASIBLE_ASSIGNMENT"}
            recommendation = client.get("/api/v1/procurement/recommendations", params={
                "material_id": 1340890, "required_kg": 100, "deadline_days": 30}).json()
            assert recommendation["recommendation"] is None
            assert recommendation["status"] == "NO_FEASIBLE_SOURCE"
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
