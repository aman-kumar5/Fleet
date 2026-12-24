"""Produce display aggregates from baseline data, excluding evaluation-only fields."""
from pathlib import Path
import json
import pandas as pd
from data_access import load_operational

ROOT = Path(__file__).resolve().parents[1]
AS_OF = pd.Timestamp("2026-12-23")


def main():
    names = ["materials","suppliers","material_suppliers","inventory_current","material_consumption",
             "supplier_performance_monthly","material_attributes","purchase_order_lines","shipments",
             "vehicle_trips","vehicles","quality_inspections","goods_receipts","disruption_events",
             "supplier_material_terms","locations","routes"]
    d = {n: load_operational(n) for n in names}
    c = d["material_consumption"]
    c["date"] = pd.to_datetime(c.date)
    window = c[c.date.between(AS_OF-pd.Timedelta(days=27),AS_OF)]
    demand = window.groupby("material_id").demand_qty_kg.sum()/28
    inv = d["inventory_current"].merge(d["materials"], on="material_id").merge(
        d["material_attributes"], on="material_id")
    inv["daily"] = inv.material_id.map(demand).fillna(0)
    inv["available"] = inv.on_hand_kg-inv.reserved_kg
    inv["cover"] = inv.available / inv.daily.replace(0,float("nan"))
    inv["value"] = inv.on_hand_kg * inv.std_cost_inr
    risk = inv.sort_values("cover").head(8)
    perf = d["supplier_performance_monthly"]
    perf = perf[perf.month >= "2026-01-01"].groupby("supplier_id")[["receipts","on_time_receipts","received_qty_kg","rejected_qty_kg"]].sum().reset_index()
    perf["ontime"] = 100*perf.on_time_receipts/perf.receipts
    perf["reject"] = 100*perf.rejected_qty_kg/perf.received_qty_kg
    perf = perf.merge(d["suppliers"]).sort_values("receipts",ascending=False)
    trips = d["vehicle_trips"]
    trips = trips[trips.dispatch_date >= "2026-01-01"]
    ships = d["shipments"]
    actual = ships[ships.actual_arrival_date.notna() & (ships.actual_arrival_date >= "2026-01-01")]
    late = actual.actual_arrival_date > actual.planned_arrival_date
    weekly = c[c.date >= "2026-09-01"].copy()
    weekly["week"] = weekly.date.dt.to_period("W-SUN").astype(str)
    weeks = weekly.groupby("week").demand_qty_kg.sum().tail(13)
    categories = inv.groupby("category_inferred").agg(materials=("material_id","count"),value=("value","sum")).sort_values("value",ascending=False)
    loc = d["locations"]
    loc = loc[loc.country.eq("India")][["location_id","name","lat","lon"]]
    po = d["purchase_order_lines"]
    open_po = po[po.status.eq("OPEN")]
    quality = d["quality_inspections"].result.value_counts().to_dict()
    src = d["material_suppliers"].groupby("material_id").supplier_id.apply(list)
    risk["suppliers"] = risk.material_id.map(src)
    routes = d["routes"].sort_values("est_road_km",ascending=False).head(6)
    ship_sample = d["shipments"][d["shipments"].status.eq("IN_TRANSIT")].head(6)
    full_weeks = weeks.iloc[:-1]
    trip_types = trips.merge(d["vehicles"][["vehicle_id","vehicle_type"]], on="vehicle_id")
    fleet_groups = trip_types.groupby("vehicle_type").utilization_pct.mean().round(1).to_dict()
    cover_groups = {"Zero available":int((inv.available <= 0).sum()),
                    "Under 10 days":int(((inv.cover < 10) & (inv.available > 0)).sum()),
                    "10 days or more":int((inv.cover >= 10).sum()),
                    "No recent demand":int(inv.cover.isna().sum())}
    result = {
        "asOf":str(AS_OF.date()),"materials":len(inv),"suppliers":len(d["suppliers"]),
        "pairs":len(d["material_suppliers"]),"singleSource":int((d["material_suppliers"].groupby("material_id").size()==1).sum()),
        "lowCover":int((inv.cover<10).sum()),"zeroStock":int((inv.on_hand_kg==0).sum()),
        "inventoryValue":float(inv.value.sum()),"stockKg":float(inv.on_hand_kg.sum()),
        "unmetKg":float(window.unmet_qty_kg.sum()),"demandKg":float(window.demand_qty_kg.sum()),
        "fleet":len(d["vehicles"]),"trips":len(trips),"utilization":float(trips.utilization_pct.mean()),
        "emptyPct":float(100*trips.empty_km.sum()/(trips.loaded_km.sum()+trips.empty_km.sum())),
        "arrivals":len(actual),"late":int(late.sum()),"onTime":float(100*(~late).mean()),
        "openLines":int(d["purchase_order_lines"].status.eq("OPEN").sum()),
        "activeDisruptions":d["disruption_events"][(d["disruption_events"].start_date <= str(AS_OF.date())) &
            (d["disruption_events"].end_date >= str(AS_OF.date()))][["event_id","event_type","description"]].to_dict("records"),
        "riskMaterials":risk[["material_id","material_description","category_inferred","cover","available","daily","suppliers"]].round(2).to_dict("records"),
        "suppliersTop":perf.head(8)[["supplier_id","supplier_name","receipts","ontime","reject"]].round(2).to_dict("records"),
        "categories":categories.reset_index().round(2).to_dict("records"),
        "weeklyDemandKg":[round(float(v),1) for v in full_weeks],
        "weekLabels":list(full_weeks.index),
        "openOrderedKg":float(open_po.ordered_qty_kg.sum()),
        "qualityResults":quality,
        "fleetGroups":fleet_groups,"coverGroups":cover_groups,
        "routes":routes[["route_id","supplier_id","origin_location_id","est_road_km"]].to_dict("records"),
        "inTransit":ship_sample[["shipment_id","po_line_id","qty_kg","dispatch_date","planned_arrival_date"]].to_dict("records"),
        "locations":loc.to_dict("records"),
        "qualityRejected":float(d["quality_inspections"].rejected_qty_kg.sum()),
        "receivedKg":float(d["goods_receipts"].received_qty_kg.sum()),
        "provenance":"SYNTHETIC_OPERATIONAL; IDs and names from REAL_MASTER; snapshot 2026-12-23"
    }
    (ROOT/"reports/design_snapshot.json").write_text(json.dumps(result,indent=2,allow_nan=False),encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k not in {"locations","riskMaterials","suppliersTop","categories"}},indent=2))


if __name__ == "__main__":
    main()
