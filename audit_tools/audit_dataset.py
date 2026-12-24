"""Read-only audit of the extracted baseline. Outputs are written outside baseline/."""
from pathlib import Path
import json
import subprocess
import sys
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "baseline" / "data"
REPORTS = ROOT / "reports"
DOCS = ROOT / "docs"
AS_OF = pd.Timestamp("2026-12-23")
KEYS = {
    "materials": "material_id", "suppliers": "supplier_id", "material_suppliers": "material_id supplier_id",
    "data_quality_flags": "flag_type ids", "sim_suppliers": "supplier_id",
    "sim_material_suppliers": "material_id supplier_id", "supplier_latent": "supplier_id",
    "bill_of_materials": "product_id material_id", "products": "product_id",
    "production_plan": "month product_id", "delivery_events": "shipment_id event_type",
    "disruption_events": "event_id", "goods_receipts": "grn_id", "inventory_current": "material_id",
    "inventory_monthly_snapshot": "snapshot_date material_id", "inventory_transactions": "",
    "locations": "location_id", "material_attributes": "material_id", "material_consumption": "date material_id",
    "purchase_order_lines": "po_line_id", "purchase_orders": "po_id", "quality_inspections": "inspection_id",
    "routes": "route_id", "shipments": "shipment_id", "supplier_material_terms": "material_id supplier_id",
    "supplier_performance_monthly": "supplier_id month", "supplier_price_history": "material_id supplier_id effective_from",
    "supplier_profile": "supplier_id", "trip_shipments": "trip_id shipment_id", "vehicle_trips": "trip_id",
    "vehicles": "vehicle_id", "weather_traffic_daily": "date",
}


def provenance(path):
    if path.stem == "data_quality_flags":
        return "DERIVED_FROM_REAL_MASTER"
    if path.parent.name == "master":
        return "REAL_MASTER"
    if path.parent.name == "simulation_entities":
        return "SYNTHETIC_CANDIDATE"
    if path.parent.name == "ground_truth":
        return "SYNTHETIC_OPERATIONAL / offline evaluation only"
    return "SYNTHETIC_OPERATIONAL"


def main():
    REPORTS.mkdir(exist_ok=True)
    DOCS.mkdir(exist_ok=True)
    frames, inventory, checks, relations = {}, [], [], []
    for path in sorted(DATA.rglob("*.csv")):
        df = pd.read_csv(path)
        frames[path.stem] = df
        key = KEYS.get(path.stem, "").split()
        cols = []
        for col in df.columns:
            s = df[col]
            info = {"name": col, "dtype": str(s.dtype), "nulls": int(s.isna().sum()),
                    "distinct": int(s.nunique(dropna=True))}
            if pd.api.types.is_numeric_dtype(s) and s.notna().any():
                info.update(min=float(s.min()), max=float(s.max()))
            cols.append(info)
        inventory.append({"file": path.relative_to(DATA).as_posix(), "rows": len(df),
                          "provenance": provenance(path), "key": key, "columns": cols,
                          "duplicate_rows": int(df.duplicated().sum()),
                          "duplicate_keys": int(df.duplicated(key).sum()) if key else None})

    def check(name, mask, severity, correction, frame=None):
        mask = pd.Series(mask).fillna(True).astype(bool)
        examples = []
        if frame is not None and mask.any():
            examples = json.loads(frame.loc[mask.to_numpy()].head(5).to_json(orient="records", date_format="iso"))
        row = {"check": name, "status": "FAIL" if mask.any() else "PASS", "severity": severity,
               "failed_count": int(mask.sum()), "examples": examples, "suggested_correction": correction}
        checks.append(row)
        return row

    for item in inventory:
        name = Path(item["file"]).stem
        if item["key"]:
            df = frames[name]
            check(f"{name}: unique key", df.duplicated(item["key"], keep=False), "HIGH",
                  "Investigate duplicate keys before ingestion.", df[item["key"]])

    links = [
        ("material_suppliers","material_id","materials","material_id"),
        ("material_suppliers","supplier_id","suppliers","supplier_id"),
        ("supplier_material_terms","material_id","materials","material_id"),
        ("supplier_material_terms","supplier_id","suppliers","supplier_id"),
        ("supplier_profile","supplier_id","suppliers","supplier_id"),
        ("supplier_profile","location_id","locations","location_id"),
        ("bill_of_materials","product_id","products","product_id"),
        ("bill_of_materials","material_id","materials","material_id"),
        ("production_plan","product_id","products","product_id"),
        ("material_consumption","material_id","materials","material_id"),
        ("inventory_transactions","material_id","materials","material_id"),
        ("inventory_current","material_id","materials","material_id"),
        ("inventory_monthly_snapshot","material_id","materials","material_id"),
        ("purchase_order_lines","po_id","purchase_orders","po_id"),
        ("purchase_order_lines","supplier_id","suppliers","supplier_id"),
        ("purchase_order_lines","material_id","materials","material_id"),
        ("shipments","po_line_id","purchase_order_lines","po_line_id"),
        ("shipments","origin_location_id","locations","location_id"),
        ("shipments","destination_location_id","locations","location_id"),
        ("goods_receipts","shipment_id","shipments","shipment_id"),
        ("goods_receipts","po_line_id","purchase_order_lines","po_line_id"),
        ("quality_inspections","grn_id","goods_receipts","grn_id"),
        ("delivery_events","shipment_id","shipments","shipment_id"),
        ("vehicle_trips","vehicle_id","vehicles","vehicle_id"),
        ("trip_shipments","trip_id","vehicle_trips","trip_id"),
        ("trip_shipments","shipment_id","shipments","shipment_id"),
        ("routes","supplier_id","suppliers","supplier_id"),
        ("routes","origin_location_id","locations","location_id"),
        ("routes","destination_location_id","locations","location_id"),
        ("supplier_price_history","supplier_id","suppliers","supplier_id"),
        ("supplier_performance_monthly","supplier_id","suppliers","supplier_id"),
        ("sim_material_suppliers","supplier_id","sim_suppliers","supplier_id"),
        ("sim_material_suppliers","material_id","materials","material_id"),
    ]
    for child, field, parent, pk in links:
        df = frames[child]
        mask = ~df[field].isin(frames[parent][pk])
        result = check(f"{child}.{field} -> {parent}.{pk}", mask, "HIGH",
                       "Resolve missing references without changing master IDs.", df[[field]])
        relations.append({"child": child, "field": field, "parent": parent, "key": pk,
                          "status": result["status"], "failed_count": result["failed_count"]})
    pol, sh, gr, qc = [frames[n] for n in ["purchase_order_lines","shipments","goods_receipts","quality_inspections"]]
    tx, cur, con = [frames[n] for n in ["inventory_transactions","inventory_current","material_consumption"]]
    trip, loads, vehicles = [frames[n] for n in ["vehicle_trips","trip_shipments","vehicles"]]
    pairs = set(map(tuple, frames["material_suppliers"][["material_id","supplier_id"]].to_numpy()))
    check("PO uses listed material-supplier pair", [tuple(x) not in pairs for x in pol[["material_id","supplier_id"]].to_numpy()],
          "HIGH", "Investigate unlisted sourcing relationships.", pol[["po_line_id","material_id","supplier_id"]])
    check("Candidate suppliers excluded from PO", pol.supplier_id.isin(frames["sim_suppliers"].supplier_id),
          "CRITICAL", "Exclude NOT_QUALIFIED candidates from procurement.", pol[["po_line_id","supplier_id"]])
    check("Demand = issued + unmet", (con.demand_qty_kg-con.issued_qty_kg-con.unmet_qty_kg).abs() > .011,
          "HIGH", "Reconcile demand and issue quantities.", con[["date","material_id","demand_qty_kg","issued_qty_kg","unmet_qty_kg"]])
    q = gr.merge(qc, on="grn_id", suffixes=("","_qc"))
    check("Receipt = accepted + rejected", (q.received_qty_kg-q.accepted_qty_kg-q.rejected_qty_kg).abs() > .011,
          "HIGH", "Reconcile inspection and receipt quantities.", q[["grn_id","received_qty_kg","accepted_qty_kg","rejected_qty_kg"]])
    s = sh.merge(pol[["po_line_id","ordered_qty_kg","po_id"]], on="po_line_id")
    check("Shipment quantity <= ordered", s.qty_kg > s.ordered_qty_kg+.011, "HIGH", "Resolve over-allocation.", s[["shipment_id","qty_kg","ordered_qty_kg"]])
    r = gr.merge(sh[["shipment_id","qty_kg","actual_arrival_date"]], on="shipment_id")
    check("Receipt quantity <= shipment", r.received_qty_kg > r.qty_kg+.011, "HIGH", "Reconcile shipment allocations.", r[["grn_id","received_qty_kg","qty_kg"]])
    check("Receipt not before arrival", pd.to_datetime(r.receipt_date) < pd.to_datetime(r.actual_arrival_date), "HIGH",
          "Review event sequencing.", r[["grn_id","receipt_date","actual_arrival_date"]])
    p = sh.merge(pol[["po_line_id","po_id"]]).merge(frames["purchase_orders"][["po_id","order_date"]])
    check("Order <= dispatch <= arrival", (pd.to_datetime(p.order_date)>pd.to_datetime(p.dispatch_date)) |
          (pd.to_datetime(p.actual_arrival_date)<pd.to_datetime(p.dispatch_date)), "HIGH", "Correct event sequencing.",
          p[["shipment_id","order_date","dispatch_date","actual_arrival_date"]])
    check("Nonnegative ledger balance", tx.balance_kg < -.011, "HIGH", "Reconcile stock movements.", tx[["material_id","txn_date","balance_kg"]])
    totals = tx.groupby("material_id").qty_kg.sum().reindex(cur.material_id).to_numpy()
    check("Ledger total = current on hand", np.abs(totals-cur.on_hand_kg.to_numpy()) > .1, "HIGH",
          "Investigate ledger/snapshot differences and rounding.", cur[["material_id","on_hand_kg"]])
    check("Reserved <= on hand", cur.reserved_kg > cur.on_hand_kg+.011, "HIGH", "Review reservations.", cur[["material_id","on_hand_kg","reserved_kg"]])
    check("Trip load <= capacity", trip.load_kg > trip.capacity_kg+.01, "HIGH", "Reassign feasible loads.", trip[["trip_id","load_kg","capacity_kg"]])
    allocation = loads.groupby("trip_id").qty_kg.sum().reindex(trip.trip_id).to_numpy()
    check("Trip allocation = load", np.isnan(allocation) | (np.abs(allocation-trip.load_kg.to_numpy()) > .1), "HIGH",
          "Reconcile trip allocations.", trip[["trip_id","load_kg"]])
    alloc_ship = loads.groupby("shipment_id").qty_kg.sum().reindex(sh.shipment_id, fill_value=0).to_numpy()
    check("Trip allocation <= shipment", alloc_ship > sh.qty_kg.to_numpy()+.1, "HIGH",
          "Reconcile shipment allocations.", sh[["shipment_id","qty_kg"]])
    t = trip.sort_values(["vehicle_id","dispatch_date"])
    prev = t.groupby("vehicle_id").return_date.shift()
    check("Vehicle trips do not overlap", pd.to_datetime(t.dispatch_date) < pd.to_datetime(prev), "HIGH",
          "Review vehicle availability.", t[["trip_id","vehicle_id","dispatch_date"]])
    terms = frames["supplier_material_terms"]
    moq = pol.merge(terms, on=["material_id","supplier_id"])
    check("PO >= MOQ", moq.ordered_qty_kg < moq.moq_kg-.011, "HIGH", "Respect MOQ and lot constraints.", moq[["po_line_id","ordered_qty_kg","moq_kg"]])
    check("PO lot multiples", (moq.ordered_qty_kg % moq.lot_size_kg).abs() > .011, "MEDIUM", "Round to feasible lot multiples.", moq[["po_line_id","ordered_qty_kg","lot_size_kg"]])
    order_month = pol.merge(frames["purchase_orders"][["po_id","order_date"]])
    order_month["month"] = order_month.order_date.str[:7]
    capacity = order_month.groupby(["material_id","supplier_id","month"]).ordered_qty_kg.sum().reset_index().merge(terms)
    check("Monthly orders <= pair capacity", capacity.ordered_qty_kg > capacity.monthly_capacity_kg+.01, "HIGH",
          "Review supplier capacity assumptions.", capacity[["material_id","supplier_id","month","ordered_qty_kg","monthly_capacity_kg"]])
    for name, df in [("consumption",con),("receipts",gr),("current inventory",cur),("trip",trip)]:
        fields = [c for c in df if c.endswith("_kg") and pd.api.types.is_numeric_dtype(df[c])]
        for field in fields:
            check(f"{name}: {field} nonnegative", df[field] < -.011, "HIGH", "Investigate invalid quantity.", df[[field]])

    cover = []
    ci = cur.set_index("material_id")
    cd = con.copy()
    cd["date"] = pd.to_datetime(cd.date)
    for days in (7,28,56):
        win = cd[cd.date.between(AS_OF-pd.Timedelta(days=days-1), AS_OF)]
        demand = win.groupby("material_id").demand_qty_kg.sum().reindex(ci.index,fill_value=0)/days
        issued = win.groupby("material_id").issued_qty_kg.sum().reindex(ci.index,fill_value=0)/days
        observed = win.groupby("material_id").demand_qty_kg.mean().reindex(ci.index)
        for method, den in [("calendar_demand",demand),("calendar_issued",issued),("observed_row_demand",observed)]:
            for numerator, qty in [("on_hand",ci.on_hand_kg),("available",ci.on_hand_kg-ci.reserved_kg),
                                   ("position",ci.on_hand_kg-ci.reserved_kg+ci.on_order_kg)]:
                days_cover = qty / den.replace(0,np.nan)
                cover.append({"window_days":days,"denominator":method,"numerator":numerator,
                              "below_10":int((days_cover < 10).sum()),"undefined":int(days_cover.isna().sum())})

    bom = frames["bill_of_materials"]
    plan = frames["production_plan"].copy()
    plan["month"] = pd.to_datetime(plan.month).dt.to_period("M").astype(str)
    # Exclude the incomplete as-of month and future plans from historical comparisons.
    plan = plan[(plan.month >= "2024-01") & (plan.month < str(AS_OF.to_period("M")))]
    expected = plan.merge(bom, on="product_id")
    expected["gross_kg"] = expected.planned_pieces * expected.kg_per_piece
    expected = expected.groupby(["month","material_id"]).gross_kg.sum().reset_index()
    observed = cd.assign(month=cd.date.dt.to_period("M").astype(str)).groupby(["month","material_id"]).demand_qty_kg.sum().reset_index()
    recon = expected.merge(observed, how="left").fillna({"demand_qty_kg":0})
    recon["difference_kg"] = recon.demand_qty_kg-recon.gross_kg
    recon.to_csv(REPORTS/"bom_monthly_comparison.csv", index=False)
    semantic = [
        {"check":"Plan × BOM differs from simulated demand", "status":"WARN", "severity":"CRITICAL",
         "failed_count":int((recon.difference_kg.abs() > .011).sum()),
         "examples":recon[recon.difference_kg.abs() > .011].head(3).to_json(orient="records"),
         "suggested_correction":"Approve production-driven demand and explicit scrap and allocation rules."},
        {"check":"Review flags labelled REAL_MASTER", "status":"WARN", "severity":"HIGH",
         "failed_count":int(frames["data_quality_flags"].data_source.eq("REAL_MASTER").sum()),
         "examples":"See data/master/data_quality_flags.csv",
         "suggested_correction":"Use the derived provenance overlay."},
        {"check":"Historical reservation ledger absent", "status":"WARN", "severity":"HIGH",
         "failed_count":None, "examples":"Only inventory_current contains reserved_kg",
         "suggested_correction":"Define and approve reservation events before generating history."},
        {"check":"Live position evidence absent", "status":"WARN", "severity":"HIGH",
         "failed_count":None, "examples":"No GPS trajectory dataset",
         "suggested_correction":"Label location and transport views as simulated."},
    ]
    existing = subprocess.run([sys.executable,str(ROOT/"baseline/scripts/validate_data.py")],
                              capture_output=True,text=True,check=False)
    (REPORTS/"original_validation.txt").write_text(existing.stdout+existing.stderr, encoding="utf-8")
    audit = {"as_of":str(AS_OF.date()),"csv_count":len(inventory),"files":inventory,
             "checks":checks,"semantic_findings":semantic,"relationships":relations,"cover_comparison":cover,
             "original_validation_exit_code":existing.returncode,
             "bom_monthly_comparison":{"rows":len(recon),"mean_absolute_difference_kg":float(recon.difference_kg.abs().mean()),
                                      "note":"Gross plan only; scrap, rework and allocations absent."}}
    (REPORTS/"dataset_audit.json").write_text(json.dumps(audit,indent=2,allow_nan=False),encoding="utf-8")
    pd.DataFrame([{k:v for k,v in c.items() if k!="examples"} for c in checks]).to_csv(REPORTS/"data_quality_summary.csv",index=False)
    pd.DataFrame(relations).to_csv(REPORTS/"relationship_validation.csv",index=False)
    anomalies = [{**c,"examples":json.dumps(c["examples"])} for c in checks if c["status"]=="FAIL"] + semantic
    pd.DataFrame(anomalies,columns=["check","status","severity","failed_count","examples","suggested_correction"]).to_csv(REPORTS/"anomaly_report.csv",index=False)
    pd.DataFrame(cover).to_csv(REPORTS/"cover_comparison.csv",index=False)
    dictionary = ["# Data dictionary", "", "Keys are proposed audit keys. Inventory transactions have no unique transaction ID.",
                  "Units follow suffixes such as kg, km, INR, days and pct. Dates are calendar dates in the source.", ""]
    for f in inventory:
        dictionary.extend([f"## {f['file']}",f"Rows {f['rows']:,} · Provenance {f['provenance']} · Key {' + '.join(f['key']) or 'none'}",
                           "", "| Column | Type | Nulls | Distinct |", "|---|---|---:|---:|"])
        dictionary.extend(f"| {c['name']} | {c['dtype']} | {c['nulls']} | {c['distinct']} |" for c in f["columns"])
        dictionary.append("")
    (DOCS/"DATA_DICTIONARY.md").write_text("\n".join(dictionary),encoding="utf-8")
    print(f"Audited {len(inventory)} CSVs, {len(checks)} checks, {sum(c['status']=='FAIL' for c in checks)} failures.")


if __name__ == "__main__":
    main()
