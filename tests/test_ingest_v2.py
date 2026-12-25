import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from supplychainiq.db.ingest import DATA, ingest
from supplychainiq.db.ingest_v2 import ingest_v2, sha256
from supplychainiq.db.models import Base, DatasetArtifact, DatasetRecord, InventorySnapshot, SupplierPerformance
from supplychainiq.generation.config import GenerationConfig
from supplychainiq.generation.run import INPUTS
from supplychainiq.generation.simulator import simulate
from test_generation import fixture


class V2IngestionTests(unittest.TestCase):
    def test_ingest_repeat_and_tamper(self):
        engine = create_engine("sqlite://", poolclass=StaticPool, execution_options={
            "schema_translate_map": {s: None for s in ("master", "inventory", "intelligence", "governance", "simulation", "assistant")}})
        Base.metadata.create_all(engine)
        try:
            with TemporaryDirectory() as tmp:
                folder = Path(tmp)
                config = GenerationConfig(start="2026-01-01", end="2026-01-31", seed=7)
                tables = simulate(config, **fixture())
                # Use a real master identity for the database projection.
                material_id = 1340890
                for frame in tables.values():
                    if "supplier_id" in frame:
                        frame["supplier_id"] = 159518
                    if "material_id" in frame:
                        frame["material_id"] = material_id
                    if "material_id" not in frame and "kg_per_piece" in frame:
                        frame["material_id"] = material_id
                for name, frame in tables.items():
                    frame["data_source"] = "SYNTHETIC_OPERATIONAL"
                    frame["dataset_version"] = "v2"
                    frame.to_csv(folder / (name + ".csv"), index=False)
                manifest = {"dataset_version": "v2", "generator_version": "2.3.0", "seed": 7,
                            "configuration": config.as_dict(), "status": "PASS",
                            "source_hashes": {p: sha256(DATA / p) for p in INPUTS.values()},
                            "output_hashes": {p.name: sha256(p) for p in folder.glob("*.csv")}}
                (folder / "run_metadata.json").write_text(json.dumps(manifest), encoding="utf-8")
                with Session(engine) as session, session.begin():
                    ingest(session)
                    result = ingest_v2(session, folder, "v2-test")
                    self.assertGreater(result["inserted"], 0)
                with Session(engine) as session, session.begin():
                    self.assertEqual(ingest_v2(session, folder, "v2-test")["inserted"], 0)
                    self.assertEqual(session.get(DatasetRecord, "v2-test").details["seed"], 7)
                    self.assertEqual(session.get(DatasetRecord, "v2-test").mode, "V2")
                    performance = session.scalars(select(SupplierPerformance).where(
                        SupplierPerformance.dataset_version == "v2-test")).all()
                    self.assertTrue(performance)
                    self.assertTrue(all(r.on_time_receipts is None for r in performance))
                    self.assertEqual(sum(r.receipts for r in performance), len(tables["receipts"]))
                    self.assertGreater(session.scalar(select(func.count()).select_from(DatasetArtifact)), 0)
                    self.assertGreater(session.scalar(select(func.count()).select_from(InventorySnapshot)
                        .where(InventorySnapshot.dataset_version == "v2-test")), 0)
                (folder / "consumption.csv").write_text("tampered", encoding="utf-8")
                with Session(engine) as session, self.assertRaisesRegex(ValueError, "hash mismatch"):
                    ingest_v2(session, folder, "v2-test")
        finally:
            engine.dispose()
