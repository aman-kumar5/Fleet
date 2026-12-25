from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from supplychainiq.db.models import Base, InventorySnapshot, SimulationRun
from supplychainiq.generation.config import GenerationConfig
from supplychainiq.simulations import run_scenario
from supplychainiq.operations_api import run_view


def test_scenario_isolated_and_paired():
    engine = create_engine("sqlite://", execution_options={"schema_translate_map": {
        s: None for s in ("master", "inventory", "intelligence", "governance", "simulation", "assistant")}})
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as session, session.begin():
            row = run_scenario(session, GenerationConfig(scenario="TRANSPORT_DISRUPTION"))
            assert row.results["provenance"] == "SIMULATED_SCENARIO"
            assert row.results["uncertainty"].startswith("Single paired seed")
            assert "production_pieces_at_risk_proxy" in row.results["scenario"]
            assert isinstance(row.results["affected_materials"], list)
            assert "materials" not in run_view(row, summary=True)["results"]["scenario"]
            assert "materials" in run_view(row)["results"]["scenario"]
            assert session.scalar(select(func.count()).select_from(InventorySnapshot)) == 0
            assert session.scalar(select(func.count()).select_from(SimulationRun)) == 1
    finally:
        engine.dispose()
