import os
import json
import subprocess
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
import pytest
from sqlalchemy import create_engine, func, inspect, insert, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from supplychainiq.db.ingest import VERSION, ingest
from supplychainiq.db.ingest_v2 import ingest_v2
from supplychainiq.db.ingest_evidence import ingest_evidence
from supplychainiq.db.models import DatasetRecord, InventorySnapshot, Material, SupplierPerformance
from supplychainiq.db.repository import SnapshotRepository
from supplychainiq.services import IntelligenceService
from supplychainiq.operations import OperationsService
from supplychainiq.generation.config import GENERATOR_VERSION, GenerationConfig
from supplychainiq.simulations import run_scenario


@pytest.mark.skipif(not os.environ.get("SUPPLYCHAINIQ_PG_TEST_URL"), reason="Disposable PostgreSQL not configured")
def test_postgres_migration_ingestion_and_transactions(monkeypatch, tmp_path):
    url = os.environ["SUPPLYCHAINIQ_PG_TEST_URL"]
    engine = create_engine(url)
    try:
        # Refuse to run migrations on a database containing application schemas.
        with engine.connect() as conn:
            assert not set(inspect(conn).get_schema_names()) & {"master", "inventory", "governance", "intelligence"}
        monkeypatch.setenv("DATABASE_URL", url)
        command.upgrade(Config("alembic.ini"), "0004_assistant_sessions")
        # Exercise the migration on an already-imported V2 registry and artifacts.
        with engine.begin() as conn:
            conn.execute(text("INSERT INTO master.suppliers (supplier_id, name) VALUES (999998, 'Legacy fixture')"))
            conn.execute(text("""INSERT INTO governance.dataset_registry
                (version, snapshot_date, source_hashes, details) VALUES
                ('legacy-fixture', '2026-01-31', CAST(:hashes AS json), CAST(:details AS json))"""),
                {"hashes": "{}", "details": json.dumps({"mode": "V2", "run_id": "legacy-run",
                    "generator_version": "2.2.1", "seed": 42, "validation_status": "PASS",
                    "reconciliation_status": "PASS"})})
            for table, payload in (("purchase_orders", {"po_id": "P1", "supplier_id": 999998}),
                                   ("receipts", {"po_id": "P1", "date": "2026-01-12",
                                                 "received_kg": 10, "rejected_kg": 2})):
                conn.execute(text("""INSERT INTO governance.dataset_artifact_rows
                    (dataset_version, table_name, row_number, payload)
                    VALUES ('legacy-fixture', :table, 0, CAST(:payload AS json))"""),
                    {"table": table, "payload": json.dumps(payload)})
        command.upgrade(Config("alembic.ini"), "head")
        with Session(engine) as session, session.begin():
            legacy = session.get(DatasetRecord, "legacy-fixture")
            assert (legacy.mode, legacy.run_id, legacy.seed, legacy.generator_version) == ("V2", "legacy-run", 42, "2.2.1")
            projection = session.get(SupplierPerformance, ("legacy-fixture", 999998, __import__("datetime").date(2026, 1, 1)))
            assert (projection.receipts, projection.on_time_receipts, projection.received_kg, projection.rejected_kg) == (1, None, 10, 2)
            session.execute(text("DELETE FROM intelligence.supplier_performance WHERE dataset_version = 'legacy-fixture'"))
            session.execute(text("DELETE FROM governance.dataset_artifact_rows WHERE dataset_version = 'legacy-fixture'"))
            session.execute(text("DELETE FROM governance.dataset_registry WHERE version = 'legacy-fixture'"))
            session.execute(text("DELETE FROM master.suppliers WHERE supplier_id = 999998"))
        with engine.connect() as conn:
            inspector = inspect(conn)
            assert "dataset_registry" in inspector.get_table_names(schema="governance")
            assert inspector.get_foreign_keys("inventory_snapshots", schema="inventory")
            assert inspector.get_indexes("inventory_snapshots", schema="inventory")
        with Session(engine) as session, session.begin():
            assert ingest(session)
            assert ingest_evidence(session)["status"] == "INSERTED"
            assert ingest_v2(session, Path("data/generated/v2_2_1_baseline_seed42"), "v2-integration")["inserted"] > 0
        with Session(engine) as session, session.begin():
            assert not ingest(session)
            assert ingest_evidence(session)["status"] == "SKIPPED"
            assert ingest_v2(session, Path("data/generated/v2_2_1_baseline_seed42"), "v2-integration")["inserted"] == 0
            repo = SnapshotRepository(session)
            for version in (VERSION, "v2-integration"):
                snapshot = repo.dataset(version).snapshot_date
                assert repo.inventory(version, snapshot, 28)
                assert repo.suppliers(version, snapshot)
                assert repo.material_sources()
                assert repo.dataset(version).validation_status == "PASS"
            v2 = session.get(DatasetRecord, "v2-integration")
            assert (v2.mode, v2.seed, v2.generator_version) == ("V2", 42, "2.2.1")
            assert session.scalars(select(SupplierPerformance).where(
                SupplierPerformance.dataset_version == "v2-integration")).first().on_time_receipts is None
            intelligence = IntelligenceService(repo)
            operations = OperationsService(intelligence)
            profile = next(r for r in intelligence.suppliers(VERSION)[1] if r["supplier_id"] == 193269)
            score = operations.supplier_score(VERSION, 193269, profile)
            assert score["evidence_basis"]["inspection_records_ytd"] >= 0
            assert not score["sourcing_eligible"]
            assert operations.quality_summary("v2-integration")["status"] == "NOT_AVAILABLE"
            assert operations.receipt_quality("v2-integration")["received_kg"] > 0
        current_run = tmp_path / "current-v2"
        subprocess.run([sys.executable, "-m", "supplychainiq.generation.run", "--output", str(current_run),
                        "--seed", "42", "--start", "2026-10-01", "--end", "2026-10-31"], check=True)
        with Session(engine) as session, session.begin():
            assert ingest_v2(session, current_run, "v2-current-integration")["inserted"] > 0
        with Session(engine) as session, session.begin():
            assert ingest_v2(session, current_run, "v2-current-integration")["status"] == "SKIPPED"
            assert session.get(DatasetRecord, "v2-current-integration").generator_version == GENERATOR_VERSION
            before = session.scalar(select(func.count()).select_from(InventorySnapshot))
            scenario = run_scenario(session, GenerationConfig(scenario="SHIPMENT_DELAY",
                                    start="2026-10-01", end="2026-10-12"))
            assert scenario.results["affected_materials"] is not None
            assert "production_pieces_at_risk_proxy" in scenario.results["scenario"]
            assert session.scalar(select(func.count()).select_from(InventorySnapshot)) == before
        with Session(engine) as session:
            with pytest.raises(IntegrityError):
                with session.begin():
                    session.execute(insert(Material), [{"material_id": 1340890, "description": "duplicate"}])
            with pytest.raises(RuntimeError):
                with session.begin():
                    session.add(DatasetRecord(version="rollback-test", snapshot_date=__import__("datetime").date(2026, 1, 1),
                                              source_hashes={}))
                    session.flush()
                    raise RuntimeError("rollback")
            assert session.get(DatasetRecord, "rollback-test") is None
    finally:
        engine.dispose()
