"""Load the verified historical baseline into the migrated PostgreSQL schema."""
import hashlib
import argparse
import csv
import json
import os
from datetime import date
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, insert, select
from sqlalchemy.orm import Session
from .models import (DatasetRecord, Material, Supplier, MaterialSupplier, MaterialAttribute,
                     InventorySnapshot, DemandDaily, SupplierPerformance)
from .ingestion_report import emit_report, failed_report

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "baseline/data"
VERSION = "baseline-2026-12-23"
FILES = ("master/materials.csv","master/suppliers.csv","master/material_suppliers.csv",
         "synthetic/material_attributes.csv","synthetic/inventory_current.csv",
         "synthetic/material_consumption.csv","synthetic/supplier_performance_monthly.csv")


def verified_hashes() -> dict:
    frozen = json.loads((ROOT/"reports/baseline_hashes.json").read_text(encoding="utf-8"))
    expected = {entry["file"]:entry["sha256"] for entry in frozen["files"]}
    hashes = {}
    for name in FILES:
        actual = hashlib.sha256((DATA/name).read_bytes()).hexdigest()
        if actual != expected.get("data/"+name):
            raise ValueError(f"Baseline hash mismatch: {name}")
        hashes[name] = actual
    return hashes


def ingest_report(session: Session) -> dict:
    hashes = verified_hashes()
    existing = session.get(DatasetRecord, VERSION)
    if existing:
        if existing.source_hashes != hashes:
            raise ValueError("Existing dataset version has different source hashes")
        count = (existing.details or {}).get("source_rows")
        if count is None:
            count = 0
            for name in FILES:
                with (DATA / name).open(encoding="utf-8", newline="") as stream:
                    count += sum(1 for _ in csv.reader(stream)) - 1
        return {"status": "SKIPPED", "dataset_version": VERSION, "count_basis": "source_rows",
                "inserted": 0, "updated": 0, "skipped": count, "rejected": 0}
    frames = {name:pd.read_csv(DATA/name) for name in FILES}
    materials, suppliers, pairs, attrs, stock, demand, perf = (frames[n] for n in FILES)
    if materials.material_id.duplicated().any() or suppliers.supplier_id.duplicated().any():
        raise ValueError("Duplicate master IDs")
    if pairs.duplicated(["material_id","supplier_id"]).any():
        raise ValueError("Duplicate master relationships")
    if not pairs.material_id.isin(materials.material_id).all() or not pairs.supplier_id.isin(suppliers.supplier_id).all():
        raise ValueError("Unresolved master relationships")
    if (stock.reserved_kg > stock.on_hand_kg + .001).any() or (stock.on_hand_kg < 0).any():
        raise ValueError("Invalid inventory snapshot")
    if ((demand.demand_qty_kg-demand.issued_qty_kg-demand.unmet_qty_kg).abs() > .011).any():
        raise ValueError("Demand does not reconcile")
    source_rows = sum(len(frame) for frame in frames.values())
    session.add(DatasetRecord(version=VERSION, snapshot_date=date(2026,12,23), source_hashes=hashes,
                              mode="HISTORICAL", run_id=VERSION, validation_status="PASS",
                              reconciliation_status="PASS",
                              details={"mode":"HISTORICAL", "validation_status":"PASS",
                                       "reconciliation_status":"PASS", "run_id":VERSION,
                                       "source_rows": source_rows}))
    session.flush()

    def master_rows(model, key, value, frame):
        present = dict(session.execute(select(getattr(model,key),getattr(model,value))).all())
        rows = []
        for row in frame.to_dict("records"):
            if row[key] in present:
                if present[row[key]] != row[value]:
                    raise ValueError(f"Master identity changed: {key} {row[key]}")
            else:
                rows.append({key:row[key],value:row[value]})
        if rows:
            session.execute(insert(model),rows)
        return len(rows)

    inserted_master = master_rows(Material,"material_id","description",materials.rename(columns={"material_description":"description"}))
    inserted_master += master_rows(Supplier,"supplier_id","name",suppliers.rename(columns={"supplier_name":"name"}))
    present_pairs = set(session.execute(select(MaterialSupplier.material_id,MaterialSupplier.supplier_id)).all())
    rows = [{"material_id":int(r.material_id),"supplier_id":int(r.supplier_id)}
            for r in pairs.itertuples() if (r.material_id,r.supplier_id) not in present_pairs]
    if rows:
        session.execute(insert(MaterialSupplier),rows)
    inserted_master += len(rows)
    session.execute(insert(MaterialAttribute),[
        {"dataset_version":VERSION,"material_id":int(r.material_id),"category":r.category_inferred,
         "unit":r.base_uom,"standard_cost_inr":float(r.std_cost_inr)} for r in attrs.itertuples()])
    session.execute(insert(InventorySnapshot),[
        {"dataset_version":VERSION,"material_id":int(r.material_id),"snapshot_date":date.fromisoformat(r.as_of_date),
         "on_hand_kg":float(r.on_hand_kg),"reserved_kg":float(r.reserved_kg),"inbound_kg":float(r.on_order_kg),
         "inbound_basis":"OPEN_UNVERIFIED","backorders_kg":None,"provenance":"SYNTHETIC_OPERATIONAL"}
        for r in stock.itertuples()])
    demand_rows = demand.rename(columns={"demand_qty_kg":"demand_kg","issued_qty_kg":"issued_kg",
                                         "unmet_qty_kg":"unmet_kg"})
    for chunk in range(0,len(demand_rows),5000):
        rows = [{"dataset_version":VERSION,"material_id":int(r.material_id),"date":date.fromisoformat(r.date),
                 "demand_kg":float(r.demand_kg),"issued_kg":float(r.issued_kg),"unmet_kg":float(r.unmet_kg)}
                for r in demand_rows.iloc[chunk:chunk+5000].itertuples()]
        session.execute(insert(DemandDaily),rows)
    session.execute(insert(SupplierPerformance),[
        {"dataset_version":VERSION,"supplier_id":int(r.supplier_id),"month":date.fromisoformat(r.month),
         "receipts":int(r.receipts),"on_time_receipts":int(r.on_time_receipts),
         "received_kg":float(r.received_qty_kg),"rejected_kg":float(r.rejected_qty_kg)} for r in perf.itertuples()])
    inserted = inserted_master + len(attrs) + len(stock) + len(demand) + len(perf)
    return {"status": "INSERTED", "dataset_version": VERSION, "count_basis": "source_rows",
            "inserted": inserted, "updated": 0, "skipped": source_rows - inserted, "rejected": 0}


def ingest(session: Session) -> bool:
    """Compatibility entry point for callers expecting a changed flag."""
    return ingest_report(session)["status"] == "INSERTED"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, help="Write the ingestion outcome as JSON")
    args = parser.parse_args()
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("DATABASE_URL is required")
    engine = create_engine(url)
    try:
        with Session(engine) as session, session.begin():
            report = ingest_report(session)
    except ValueError as exc:
        emit_report(failed_report(VERSION, exc), args.report)
        raise SystemExit(1) from exc
    finally:
        engine.dispose()
    emit_report(report, args.report)


if __name__ == "__main__":
    main()
