import os
from pathlib import Path

from alembic import command
from alembic.config import Config
import pytest
from sqlalchemy import create_engine, inspect, insert, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from supplychainiq.db.ingest import VERSION, ingest
from supplychainiq.db.ingest_v2 import ingest_v2
from supplychainiq.db.ingest_evidence import ingest_evidence
from supplychainiq.db.models import DatasetRecord, Material
from supplychainiq.db.repository import SnapshotRepository


@pytest.mark.skipif(not os.environ.get("SUPPLYCHAINIQ_PG_TEST_URL"), reason="Disposable PostgreSQL not configured")
def test_postgres_migration_ingestion_and_transactions(monkeypatch):
    url = os.environ["SUPPLYCHAINIQ_PG_TEST_URL"]
    engine = create_engine(url)
    try:
        # Refuse to run migrations on a database containing application schemas.
        with engine.connect() as conn:
            assert not set(inspect(conn).get_schema_names()) & {"master", "inventory", "governance", "intelligence"}
        monkeypatch.setenv("DATABASE_URL", url)
        command.upgrade(Config("alembic.ini"), "head")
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
