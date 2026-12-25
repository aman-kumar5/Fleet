from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from supplychainiq.api import app
from supplychainiq.db.ingest import ingest
from supplychainiq.db.ingest_evidence import ingest_evidence
from supplychainiq.db.models import Base
from supplychainiq.db.session import get_session
from supplychainiq.forecasting import evaluate
from supplychainiq.inventory import round_order
from supplychainiq.optimization import procurement_candidates
from supplychainiq.scoring import ScoreWeights, supplier_score
from supplychainiq.supplier_intelligence import qualification_at, supplier_evidence


def test_supplier_evidence_and_weights():
    orders = [
        {"po_line_id": str(i), "supplier_id": 1, "material_id": 10, "order_date": f"2026-01-0{i}",
         "unit_price_inr": 20, "ordered_kg": 10} for i in (1, 2, 3)]
    orders.append({"po_line_id": "other", "supplier_id": 2, "material_id": 10,
                   "order_date": "2026-01-01", "unit_price_inr": 10, "ordered_kg": 10})
    shipments = [{"po_line_id": str(i), "actual_arrival_date": f"2026-01-0{i+2}"} for i in (1, 2, 3)]
    terms = [{"supplier_id": 1, "material_id": 10, "monthly_capacity_kg": 100}]
    inspections = [{"supplier_id": 1, "date": "2026-01-05", "inspected_kg": 100, "rejected_kg": 5}]
    components, basis = supplier_evidence(1, date(2026, 1, 31), orders, shipments, terms, inspections)
    assert components == {"price": 50, "lead_consistency": 100, "capacity": 70, "quality": 95}
    assert basis["completed_shipments"] == 3
    score = supplier_score({"on_time_pct": None, "rejected_pct": None, "qualification_status": "UNKNOWN"},
                           ScoreWeights(0, 0, 1, 0, 0), components)
    assert score["score"] == 50 and score["sourcing_eligible"] is False
    assert "delivery" in score["missing_components"]
    with pytest.raises(ValueError):
        supplier_score({"on_time_pct": None, "rejected_pct": None, "qualification_status": "UNKNOWN"},
                       ScoreWeights(0, 0, 0, 0, 0))


def test_qualification_is_material_and_date_specific():
    history = [{"supplier_id": 1, "material_id": 10, "effective_from": "2026-01-01",
                "effective_to": "2026-01-31", "status": "QUALIFIED", "compatible": True}]
    assert qualification_at(history, 1, 10, date(2026, 1, 15))["status"] == "QUALIFIED"
    assert qualification_at(history, 1, 10, date(2026, 2, 1))["status"] == "EXPIRED"
    assert qualification_at(history, 1, 11, date(2026, 1, 15))["status"] == "UNKNOWN"
    assert qualification_at(None, 1, 10, date(2026, 1, 15))["history"] is None


def test_rounding_and_procurement_constraints():
    assert round_order(23, 25, 10) == 30
    assert round_order(0, 25, 10) == 0
    with pytest.raises(ValueError):
        round_order(1, 0, 0)
    candidate = {"supplier_id": 1, "qualification_status": "QUALIFIED", "compatible": True,
                 "lot_size_kg": 10, "moq_kg": 25, "capacity_kg": 50, "unit_price_inr": 2, "lead_time_days": 3}
    result = procurement_candidates(23, 4, [candidate, {**candidate, "supplier_id": 2, "compatible": None}])
    assert result["recommendation"]["expected_delivery_days"] == 3
    assert result["recommendation"]["quantity_kg"] == 30
    assert result["rejected"][0]["reasons"] == ["COMPATIBILITY_UNVERIFIED"]
    assert result["approval_required"]


def test_forecast_baseline_and_invalid_history():
    result = evaluate([float(i % 7 + 1) for i in range(70)])
    assert result["baseline_model"] == "SEASONAL_NAIVE"
    assert result["baseline_comparison"]["baseline_mae"] == 0
    assert result["baseline_comparison"]["mae_improvement_pct"] is None
    assert len(result["forecast"]) == 91
    assert evaluate([0.] * 28)["classification"] == "NO_DEMAND"
    with pytest.raises(ValueError):
        evaluate([float("nan")] * 28)


def test_phase4_api_views():
    engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False},
        execution_options={"schema_translate_map": {s: None for s in
            ("master", "inventory", "intelligence", "governance", "simulation", "assistant")}})
    Base.metadata.create_all(engine)
    with Session(engine) as session, session.begin():
        ingest(session)
        ingest_evidence(session)

    def dependency():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = dependency
    try:
        with TestClient(app) as client:
            material = client.get("/api/v1/materials/1340890").json()
            assert material["unit"] and material["replenishment_risk"]
            assert material["qualified_supplier_count"] is None
            score = client.get("/api/v1/suppliers/193269/score").json()
            assert score["evidence_basis"] and score["qualification_history"] is None
            assert score["sourcing_eligible"] is False
            quality = client.get("/api/v1/quality").json()
            assert quality["accepted_kg"] > 0 and quality["trends"]
            assert quality["partial_rejections"] >= 0
            params = {"review_period_days": 7, "safety_stock_kg": 100}
            policy = client.get("/api/v1/inventory/1340890/policy", params=params).json()
            assert policy["status"] == "INSUFFICIENT_DATA" and policy["reorder_point_kg"] is None
            result = client.get("/api/v1/procurement/recommendations", params={
                "material_id": 1340890, "target_stock_kg": 1000, "deadline_days": 30}).json()
            assert result["status"] == "UNVERIFIED"
    finally:
        app.dependency_overrides.pop(get_session, None)
        engine.dispose()
