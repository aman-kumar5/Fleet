from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from supplychainiq.api import app
from supplychainiq.db.ingest import ingest
from supplychainiq.db.ingest_evidence import ingest_evidence
from supplychainiq.db.models import Base, DatasetRecord
from supplychainiq.db.session import get_session


@pytest.fixture(scope="module")
def client():
    engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False},
        execution_options={"schema_translate_map": {s: None for s in
            ("master", "inventory", "intelligence", "governance", "simulation", "assistant")}})
    Base.metadata.create_all(engine)
    with Session(engine) as session, session.begin():
        ingest(session)
        ingest_evidence(session)
        session.add(DatasetRecord(version="empty-evidence", snapshot_date=date(2026, 1, 1),
                                  source_hashes={}, mode="V2"))

    def dependency():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = dependency
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_session, None)
        engine.dispose()


def test_list_contracts_and_sorting(client):
    for path, field in (("procurement", "ordered_kg"), ("quality/inspections", "rejected_kg"),
                        ("fleet", "trip_count"), ("fleet/trips", "load_kg"),
                        ("routes", "est_road_km"), ("shipments", "qty_kg"),
                        ("disruptions", "event_type")):
        response = client.get("/api/v1/" + path, params={"sort": field, "descending": True, "limit": 3})
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["total"] >= 3 and len(body["items"]) == 3
        assert (body["limit"], body["offset"], body["status"]) == (3, 0, "AVAILABLE")
        assert body["generated_at"] and body["dataset_version"]
        values = [item[field] for item in body["items"]]
        assert values == sorted(values, reverse=True)
    for path in ("inventory", "suppliers", "materials"):
        body = client.get("/api/v1/" + path, params={"limit": 2, "offset": 1}).json()
        assert (body["limit"], body["offset"], len(body["items"])) == (2, 1, 2)


def test_details_and_reference_routes(client):
    for path, key in (("procurement", "po_id"), ("fleet", "vehicle_id"), ("routes", "route_id"),
                      ("shipments", "shipment_id"), ("disruptions", "event_id")):
        item = client.get("/api/v1/" + path, params={"limit": 1}).json()["items"][0]
        response = client.get("/api/v1/" + path + "/" + item[key])
        assert response.status_code == 200, response.text
        assert response.json()["item"][key] == item[key]
    for path in ("dashboard", "demand/models", "demand/1340890", "demand/1340890/forecast",
                 "materials/1340890/suppliers", "materials/1340890/dependency",
                 "suppliers/193269/score", "quality", "quality/suppliers/193269",
                 "monitoring/datasets", "monitoring/validation", "monitoring/models",
                 "simulations", "assistant/sessions"):
        response = client.get("/api/v1/" + path)
        assert response.status_code == 200, (path, response.text)
    assert client.get("/health").status_code == 200


def test_errors_and_missing_evidence(client):
    for path, params, status, code in (
        ("inventory", {"dataset_version": "missing"}, 404, "DATASET_OR_SNAPSHOT_NOT_FOUND"),
        ("fleet", {"sort": "invalid"}, 422, "INVALID_REQUEST"),
        ("fleet", {"limit": 0}, 422, "INVALID_REQUEST"),
        ("procurement/recommendations", {"material_id": 1}, 422, "INVALID_REQUEST"),
        ("shipments/missing", {}, 404, "NOT_FOUND"),
    ):
        response = client.get("/api/v1/" + path, params=params)
        assert response.status_code == status
        assert response.json()["code"] == code
        assert isinstance(response.json()["detail"], str)
    response = client.get("/api/v1/fleet", params={"dataset_version": "empty-evidence"})
    assert response.json()["status"] == "NOT_AVAILABLE"
    assert response.json()["items"] == []
    quality = client.get("/api/v1/quality", params={"dataset_version": "empty-evidence"}).json()
    assert quality["status"] == "NOT_AVAILABLE" and quality["inspected_kg"] is None


def test_simulation_api_persists_isolated_run(client):
    response = client.post("/api/v1/simulations", json={
        "scenario": "HIGH_DEMAND", "start": "2026-10-01", "end": "2026-10-03"})
    assert response.status_code == 200, response.text
    run = response.json()
    assert run["results"]["provenance"] == "SIMULATED_SCENARIO"
    detail = client.get("/api/v1/simulations/" + run["run_id"])
    assert detail.status_code == 200 and detail.json()["results"] == run["results"]
    assert client.get("/api/v1/simulations").json()["items"][0]["run_id"] == run["run_id"]
    assert client.get("/api/v1/simulations/missing").status_code == 404


def test_assistant_api_persists_evidence(client, monkeypatch):
    from supplychainiq import operations_api
    from supplychainiq.assistant import chat

    def transport(path, payload=None):
        if path == "/api/tags":
            return {"models": [{"name": "qwen3.5:9b"}]}
        return {"message": {"tool_calls": [{"function": {
            "name": "get_inventory_status", "arguments": {"material_id": 1340890}}}]}}

    def local_chat(session, intelligence, version, message, session_id):
        return chat(session, intelligence, version, message, session_id, transport=transport)

    monkeypatch.setattr(operations_api, "chat", local_chat)
    response = client.post("/api/v1/assistant/chat", json={"message": "Stock for 1340890?"})
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["evidence"][0]["source_ids"] == ["1340890"]
    detail = client.get("/api/v1/assistant/sessions/" + result["session_id"])
    assert detail.status_code == 200 and len(detail.json()["turns"]) == 1
    assert any(row["session_id"] == result["session_id"]
               for row in client.get("/api/v1/assistant/sessions").json()["items"])
