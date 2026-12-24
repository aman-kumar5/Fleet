# Proposed database design

This is a proposal. No database has been created.

| Schema | Entities |
|---|---|
| master | materials, suppliers, material_suppliers |
| production | products, bom, production_plans |
| procurement | purchase_orders, purchase_order_lines, supplier_terms, supplier_prices |
| inventory | inventory_snapshots, inventory_transactions, inventory_reservations, material_consumption |
| quality | goods_receipts, quality_inspections |
| logistics | shipments, shipment_events, routes, disruptions |
| fleet | vehicles, vehicle_trips, trip_shipments |
| intelligence | forecasts, supplier_scores, risk_predictions, alerts, model_registry |
| simulation | scenarios, simulation_runs, simulation_results |
| assistant | chat_sessions, chat_messages, tool_execution_logs |

Use primary keys and foreign keys matching the source identities. Index material/date, supplier/date, PO line, shipment and vehicle/date access paths. Store provenance, dataset version and timestamps on generated records. Add model version to predictions. Store instants in UTC and display Asia/Kolkata. Keep the source date grain for date-only records.

Model receipts and shipments as one-to-many children of PO lines. Use explicit quantity reconciliation and separate supplier qualification from performance.
