"""Validate and ingest a generated run without changing the historical baseline."""
import argparse
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import re

import pandas as pd
from sqlalchemy import create_engine, insert, select
from sqlalchemy.orm import Session

from .ingest import DATA, VERSION
from .models import DatasetArtifact, DatasetRecord, DemandDaily, InventorySnapshot, MaterialAttribute
from ..generation.reconciliation import reconcile
from ..generation.run import INPUTS

REQUIRED = {"production_daily", "bom_coefficients", "requirement_detail", "requirements",
            "purchase_orders", "shipments", "shipment_events", "receipts", "returns",
            "vehicle_trips", "reservations", "inventory_transactions", "inventory_snapshots", "consumption"}
OPTIONAL = {"rejection_events"}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_run(folder: Path) -> tuple[dict, dict[str, pd.DataFrame], dict]:
    manifest_path = folder / "run_metadata.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("status") != "PASS" or manifest.get("dataset_version") != "v2":
        raise ValueError("A passing V2 manifest is required")
    expected = {name + ".csv" for name in REQUIRED}
    hashes = manifest.get("output_hashes", {})
    if not expected.issubset(hashes) or set(hashes) - expected - {n + ".csv" for n in OPTIONAL}:
        raise ValueError("Unexpected or missing V2 artifacts")
    if {p.name for p in folder.glob("*.csv")} != set(hashes):
        raise ValueError("CSV files do not match the manifest")
    source_hashes = manifest.get("source_hashes", {})
    if set(source_hashes) != set(INPUTS.values()):
        raise ValueError("Source hash list is incomplete")
    for name, digest in source_hashes.items():
        if sha256(DATA / name) != digest:
            raise ValueError(f"Source hash mismatch: {name}")
    frames = {}
    for name, digest in hashes.items():
        if sha256(folder / name) != digest:
            raise ValueError(f"Artifact hash mismatch: {name}")
        frame = pd.read_csv(folder / name)
        if not frame.empty and (not frame.data_source.eq("SYNTHETIC_OPERATIONAL").all()
                                or not frame.dataset_version.eq("v2").all()):
            raise ValueError(f"Unexpected provenance: {name}")
        frames[Path(name).stem] = frame
    checks = reconcile(frames)
    failures = [c["check"] for c in checks if c["status"] != "PASS"]
    if failures:
        raise ValueError(f"Reconciliation failed: {failures}")
    hashes = {**source_hashes, **{"output/" + k: v for k, v in hashes.items()},
              "run_metadata.json": sha256(manifest_path)}
    return manifest, frames, hashes


def ingest_v2(session: Session, folder: Path, version: str) -> dict:
    """Caller owns the transaction. The historical master dataset must already exist."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", version):
        raise ValueError("Invalid dataset version")
    manifest, frames, hashes = validate_run(folder)
    existing = session.get(DatasetRecord, version)
    if existing:
        if existing.source_hashes != hashes or (existing.details or {}).get("mode") != "V2":
            raise ValueError("Dataset version already exists with different content")
        return {"inserted": 0, "updated": 0, "skipped": sum(map(len, frames.values())), "rejected": 0}
    if not session.get(DatasetRecord, VERSION):
        raise ValueError("Ingest the historical master dataset first")
    snapshots, demand = frames["inventory_snapshots"], frames["consumption"]
    if snapshots.empty or snapshots.duplicated(["date", "material_id"]).any():
        raise ValueError("Missing or duplicate inventory snapshots")
    if demand.duplicated(["date", "material_id"]).any():
        raise ValueError("Duplicate daily demand")
    attrs = session.execute(select(MaterialAttribute).where(MaterialAttribute.dataset_version == VERSION)).scalars().all()
    known = {a.material_id for a in attrs}
    for name, frame in frames.items():
        if "material_id" in frame and not set(frame.material_id.dropna()).issubset(known):
            raise ValueError(f"Unknown material in {name}")
    last_date = date.fromisoformat(str(snapshots.date.max()))
    session.add(DatasetRecord(version=version, snapshot_date=last_date, source_hashes=hashes,
        details={"mode": "V2", "run_id": manifest.get("run_id", folder.name),
                 "generator_version": manifest["generator_version"], "seed": manifest["seed"],
                 "configuration": manifest["configuration"], "validation_status": "PASS",
                 "reconciliation_status": "PASS", "checks": manifest.get("validation", [])}))
    session.flush()
    if attrs:
        session.execute(insert(MaterialAttribute), [
            {"dataset_version": version, "material_id": a.material_id, "category": a.category,
             "unit": a.unit, "standard_cost_inr": a.standard_cost_inr} for a in attrs])
    for start in range(0, len(snapshots), 2000):
        session.execute(insert(InventorySnapshot), [
            {"dataset_version": version, "material_id": int(r.material_id),
             "snapshot_date": date.fromisoformat(r.date), "on_hand_kg": float(r.on_hand_kg),
             "reserved_kg": float(r.reserved_kg), "inbound_kg": float(r.confirmed_inbound_kg),
             "inbound_basis": "SIMULATED_CONFIRMED", "backorders_kg": float(r.backorders_kg),
             "provenance": "SYNTHETIC_OPERATIONAL"} for r in snapshots.iloc[start:start+2000].itertuples()])
    for start in range(0, len(demand), 2000):
        session.execute(insert(DemandDaily), [
            {"dataset_version": version, "material_id": int(r.material_id), "date": date.fromisoformat(r.date),
             "demand_kg": float(r.required_kg), "issued_kg": float(r.issued_kg),
             "unmet_kg": max(0.0, float(r.unmet_kg))} for r in demand.iloc[start:start+2000].itertuples()])
    for name, frame in frames.items():
        for start in range(0, len(frame), 1000):
            records = json.loads(frame.iloc[start:start+1000].to_json(orient="records", double_precision=15))
            session.execute(insert(DatasetArtifact), [
                {"dataset_version": version, "table_name": name, "row_number": start+i, "payload": row}
                for i, row in enumerate(records)])
    return {"inserted": sum(map(len, frames.values())), "updated": 0, "skipped": 0, "rejected": 0}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--version", required=True)
    args = parser.parse_args()
    if not os.environ.get("DATABASE_URL"):
        raise SystemExit("DATABASE_URL is required")
    engine = create_engine(os.environ["DATABASE_URL"])
    try:
        with Session(engine) as session, session.begin():
            report = ingest_v2(session, args.run, args.version)
        print(json.dumps(report, indent=2))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
