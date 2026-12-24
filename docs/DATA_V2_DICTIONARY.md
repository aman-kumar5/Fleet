# V2 data dictionary

All quantities are simulated kilograms unless specified. The checked run manifests identify the exact source hashes, assumptions and generator version.

| File | Grain / key | Meaning |
|---|---|---|
| production_daily | production_order_id | Daily product plan in pieces |
| bom_coefficients | product_id + material_id | Synthetic kg per piece |
| requirement_detail | production_order_id + material_id | Gross, scrap, rework and required quantities |
| requirements | date + material_id | Daily material totals |
| purchase_orders | po_id | Ordered, received, cancelled and outstanding quantities |
| shipments | shipment_id | PO allocation, planned and actual dispatch, arrival and status |
| shipment_events | shipment_id + date + event_type | Creation, delay, dispatch, failed attempt and arrival events |
| receipts | receipt_id | Accepted and rejected quantities by shipment |
| returns | return_id | Separate supplier returns linked to a receipt |
| vehicle_trips | trip_id | Simulated vehicle assignment, distance, traffic and estimated cost |
| reservations | reservation_id | Material allocated to a production order and consumed that day |
| inventory_transactions | transaction_id | Opening, receipt, issue and return movements with running balance |
| inventory_snapshots | date + material_id | End-of-day on-hand, reserved, inbound and backorders |
| consumption | date + material_id | Required, issued, returned, net and unmet quantities |

Each CSV also carries data source and dataset version. The run metadata records validation results. Shipment event keys are descriptive and may require a dedicated event ID before database ingestion.
