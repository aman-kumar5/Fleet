"""Import selected historical evidence as immutable, versioned artifact rows."""
import json
import os
import argparse
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, func, insert, select
from sqlalchemy.orm import Session

from .ingest import DATA, ROOT, VERSION
from .ingest_v2 import sha256
from .models import DatasetArtifact, DatasetRecord
from .ingestion_report import emit_report, failed_report

TABLES = ("purchase_orders", "purchase_order_lines", "goods_receipts", "quality_inspections",
          "vehicles", "vehicle_trips", "trip_shipments", "routes", "shipments", "delivery_events",
          "disruption_events", "supplier_material_terms", "locations")


def ingest_evidence(session: Session):
    dataset = session.get(DatasetRecord, VERSION)
    if not dataset:
        raise ValueError("Ingest the historical baseline first")
    frozen = json.loads((ROOT / "reports/baseline_hashes.json").read_text(encoding="utf-8"))
    expected = {r["file"]: r["sha256"] for r in frozen["files"]}
    hashes = {}
    for table in TABLES:
        name = f"synthetic/{table}.csv"
        digest = sha256(DATA / name)
        if digest != expected.get("data/" + name):
            raise ValueError(f"Historical evidence hash mismatch: {name}")
        hashes[name] = digest
    details = dict(dataset.details or {})
    if details.get("evidence_hashes") == hashes:
        count = details.get("evidence_rows")
        if count is None:
            count = session.scalar(select(func.count()).select_from(DatasetArtifact).where(
                DatasetArtifact.dataset_version == VERSION, DatasetArtifact.table_name.in_(TABLES)))
        return {"status": "SKIPPED", "dataset_version": VERSION, "count_basis": "artifact_rows",
                "inserted": 0, "updated": 0, "skipped": count, "rejected": 0, "rows": 0}
    if details.get("evidence_hashes"):
        raise ValueError("Historical evidence changed for an existing dataset")
    count = session.scalar(select(func.count()).select_from(DatasetArtifact)
                           .where(DatasetArtifact.dataset_version == VERSION))
    if count:
        raise ValueError("Unexpected historical artifact rows")
    total = 0
    for table in TABLES:
        frame = pd.read_csv(DATA / "synthetic" / f"{table}.csv")
        for start in range(0, len(frame), 1000):
            records = json.loads(frame.iloc[start:start+1000].to_json(orient="records", double_precision=15))
            session.execute(insert(DatasetArtifact), [
                {"dataset_version": VERSION, "table_name": table, "row_number": start+i, "payload": row}
                for i, row in enumerate(records)])
        total += len(frame)
    dataset.details = {**details, "evidence_hashes": hashes, "evidence_rows": total}
    return {"status": "INSERTED", "dataset_version": VERSION, "count_basis": "artifact_rows",
            "inserted": total, "updated": 0, "skipped": 0, "rejected": 0, "rows": total}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, help="Write the ingestion outcome as JSON")
    args = parser.parse_args()
    engine = create_engine(os.environ["DATABASE_URL"])
    try:
        with Session(engine) as session, session.begin():
            report = ingest_evidence(session)
        emit_report(report, args.report)
    except ValueError as exc:
        emit_report(failed_report(VERSION, exc), args.report)
        raise SystemExit(1) from exc
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
