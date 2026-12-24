"""Appends a data dictionary, read from the CSV headers, to detail.md."""
from pathlib import Path
import pandas as pd
root = Path(__file__).resolve().parents[1]
T = {  # table: (grain, key)
 "materials":("one material","material_id"), "suppliers":("one supplier","supplier_id"), "material_suppliers":("one listed pair","material_id+supplier_id"),
 "data_quality_flags":("one item to review","-"), "locations":("plant, port or site","location_id"), "supplier_profile":("assumed supplier attributes","supplier_id"),
 "products":("product family","product_id"), "production_plan":("month x product","month+product_id"), "bill_of_materials":("product x material","product_id+material_id"),
 "disruption_events":("planted event","event_id"), "supplier_material_terms":("commercial terms per pair","material_id+supplier_id"),
 "supplier_price_history":("quarterly price","pair+effective_from"), "vehicles":("truck","vehicle_id"), "weather_traffic_daily":("day","date"),
 "purchase_orders":("PO header","po_id"), "purchase_order_lines":("PO line","po_line_id"), "shipments":("shipment (one per dispatched line)","shipment_id"),
 "delivery_events":("shipment event","shipment_id+event_type"), "goods_receipts":("receipt","grn_id"), "quality_inspections":("inspection","inspection_id"),
 "vehicle_trips":("company-arranged trip","trip_id"), "trip_shipments":("load on a trip","trip_id+shipment_id"),
 "inventory_transactions":("stock movement","material_id+date+type+reference"), "material_consumption":("day x material with demand","date+material_id"),
 "inventory_monthly_snapshot":("month end x material","date+material_id"), "inventory_current":("stock at as-of date","material_id"),
 "material_attributes":("assumed material attributes","material_id"), "routes":("supplier origin to plant","route_id"),
 "supplier_performance_monthly":("supplier x month, derived from receipts","supplier_id+month"),
 "sim_suppliers":("FICTIONAL candidate supplier","supplier_id"), "sim_material_suppliers":("FICTIONAL candidate quote","material_id+supplier_id"),
 "supplier_latent":("hidden generator truth, evaluation only","supplier_id")}
out = ["---", "## Appendix: data dictionary", "Units: `_kg` kilograms, `_inr` Indian rupees, `_km` kilometres, `_days` calendar days, `_pct` percent. Blank actual dates mean the event had not happened at the as-of date.", "",
       "| File (under `data/`) | Rows | Grain | Key | Columns |", "|---|---|---|---|---|"]
for p in sorted((root/"data").rglob("*.csv")):
    d = pd.read_csv(p); g, k = T[p.stem]
    out.append(f"| `{p.relative_to(root/'data')}` | {len(d):,} | {g} | {k} | {', '.join(c for c in d.columns if c!='data_source')} |")
with open(root/"detail.md","a") as f: f.write("\n".join(out)+"\n")
