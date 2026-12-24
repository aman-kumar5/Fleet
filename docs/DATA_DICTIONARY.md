# Data dictionary

Keys are proposed audit keys. Inventory transactions have no unique transaction ID.
Units follow suffixes such as kg, km, INR, days and pct. Dates are calendar dates in the source.

## ground_truth/supplier_latent.csv
Rows 49 · Provenance SYNTHETIC_OPERATIONAL / offline evaluation only · Key supplier_id

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| supplier_id | int64 | 0 | 49 |
| latent_on_time_probability | float64 | 0 | 49 |
| latent_lot_pass_probability | float64 | 0 | 49 |

## master/data_quality_flags.csv
Rows 10 · Provenance DERIVED_FROM_REAL_MASTER · Key flag_type + ids

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| flag_type | str | 0 | 4 |
| ids | str | 0 | 10 |
| values | str | 0 | 10 |
| data_source | str | 0 | 1 |

## master/material_suppliers.csv
Rows 121 · Provenance REAL_MASTER · Key material_id + supplier_id

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| material_id | int64 | 0 | 112 |
| supplier_id | int64 | 0 | 49 |
| data_source | str | 0 | 1 |

## master/materials.csv
Rows 112 · Provenance REAL_MASTER · Key material_id

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| material_id | int64 | 0 | 112 |
| material_description | str | 0 | 109 |
| data_source | str | 0 | 1 |

## master/suppliers.csv
Rows 49 · Provenance REAL_MASTER · Key supplier_id

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| supplier_id | int64 | 0 | 49 |
| supplier_name | str | 0 | 49 |
| data_source | str | 0 | 1 |

## simulation_entities/sim_material_suppliers.csv
Rows 80 · Provenance SYNTHETIC_CANDIDATE · Key material_id + supplier_id

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| material_id | int64 | 0 | 40 |
| supplier_id | int64 | 0 | 20 |
| quoted_price_inr | float64 | 0 | 80 |
| lead_time_days | int64 | 0 | 35 |
| monthly_capacity_kg | float64 | 0 | 80 |
| sample_quality_score | float64 | 0 | 75 |
| qualification_status | str | 0 | 1 |
| data_source | str | 0 | 1 |

## simulation_entities/sim_suppliers.csv
Rows 20 · Provenance SYNTHETIC_CANDIDATE · Key supplier_id

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| supplier_id | int64 | 0 | 20 |
| supplier_name | str | 0 | 20 |
| entity_type | str | 0 | 1 |
| qualification_status | str | 0 | 1 |
| data_source | str | 0 | 1 |

## synthetic/bill_of_materials.csv
Rows 672 · Provenance SYNTHETIC_OPERATIONAL · Key product_id + material_id

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| product_id | str | 0 | 6 |
| material_id | int64 | 0 | 112 |
| kg_per_piece | float64 | 0 | 647 |
| data_source | str | 0 | 1 |

## synthetic/delivery_events.csv
Rows 7,718 · Provenance SYNTHETIC_OPERATIONAL · Key shipment_id + event_type

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| shipment_id | str | 0 | 3865 |
| event_date | str | 0 | 1067 |
| event_type | str | 0 | 2 |
| data_source | str | 0 | 1 |

## synthetic/disruption_events.csv
Rows 22 · Provenance SYNTHETIC_OPERATIONAL · Key event_id

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| event_id | str | 0 | 22 |
| event_type | str | 0 | 4 |
| start_date | str | 0 | 22 |
| end_date | str | 0 | 22 |
| supplier_id | float64 | 5 | 16 |
| port_id | str | 21 | 1 |
| magnitude | float64 | 0 | 13 |
| description | str | 0 | 5 |
| data_source | str | 0 | 1 |

## synthetic/goods_receipts.csv
Rows 3,853 · Provenance SYNTHETIC_OPERATIONAL · Key grn_id

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| grn_id | str | 0 | 3853 |
| shipment_id | str | 0 | 3853 |
| po_line_id | str | 0 | 3853 |
| material_id | int64 | 0 | 112 |
| receipt_date | str | 0 | 1014 |
| received_qty_kg | float64 | 0 | 259 |
| accepted_qty_kg | float64 | 0 | 313 |
| data_source | str | 0 | 1 |

## synthetic/inventory_current.csv
Rows 112 · Provenance SYNTHETIC_OPERATIONAL · Key material_id

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| material_id | int64 | 0 | 112 |
| as_of_date | str | 0 | 1 |
| on_hand_kg | float64 | 0 | 105 |
| reserved_kg | float64 | 0 | 105 |
| on_order_kg | float64 | 0 | 37 |
| data_source | str | 0 | 1 |

## synthetic/inventory_monthly_snapshot.csv
Rows 4,032 · Provenance SYNTHETIC_OPERATIONAL · Key snapshot_date + material_id

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| snapshot_date | str | 0 | 36 |
| material_id | int64 | 0 | 112 |
| on_hand_kg | float64 | 0 | 3891 |
| on_order_kg | float64 | 0 | 218 |
| data_source | str | 0 | 1 |

## synthetic/inventory_transactions.csv
Rows 95,303 · Provenance SYNTHETIC_OPERATIONAL · Key none

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| txn_date | str | 0 | 1088 |
| material_id | int64 | 0 | 112 |
| txn_type | str | 0 | 3 |
| qty_kg | float64 | 0 | 51575 |
| balance_kg | float64 | 0 | 90412 |
| reference_id | str | 91450 | 3853 |
| data_source | str | 0 | 1 |

## synthetic/locations.csv
Rows 52 · Provenance SYNTHETIC_OPERATIONAL · Key location_id

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| location_id | str | 0 | 52 |
| name | str | 0 | 52 |
| type | str | 0 | 3 |
| state | str | 10 | 5 |
| country | str | 0 | 6 |
| lat | float64 | 0 | 50 |
| lon | float64 | 0 | 50 |
| data_source | str | 0 | 1 |

## synthetic/material_attributes.csv
Rows 112 · Provenance SYNTHETIC_OPERATIONAL · Key material_id

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| material_id | int64 | 0 | 112 |
| category_inferred | str | 0 | 7 |
| base_uom | str | 0 | 1 |
| std_cost_inr | float64 | 0 | 112 |
| shelf_life_days | int64 | 0 | 5 |
| demand_pattern_designed | str | 0 | 2 |
| service_level_target | float64 | 0 | 1 |
| data_source | str | 0 | 1 |

## synthetic/material_consumption.csv
Rows 91,859 · Provenance SYNTHETIC_OPERATIONAL · Key date + material_id

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| date | str | 0 | 1088 |
| material_id | int64 | 0 | 112 |
| demand_qty_kg | float64 | 0 | 51340 |
| issued_qty_kg | float64 | 0 | 51151 |
| unmet_qty_kg | float64 | 0 | 762 |
| data_source | str | 0 | 1 |

## synthetic/production_plan.csv
Rows 234 · Provenance SYNTHETIC_OPERATIONAL · Key month + product_id

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| month | str | 0 | 39 |
| product_id | str | 0 | 6 |
| planned_pieces | int64 | 0 | 221 |
| data_source | str | 0 | 1 |

## synthetic/products.csv
Rows 6 · Provenance SYNTHETIC_OPERATIONAL · Key product_id

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| product_id | str | 0 | 6 |
| product_family | str | 0 | 6 |
| fired_weight_kg | int64 | 0 | 6 |
| data_source | str | 0 | 1 |

## synthetic/purchase_order_lines.csv
Rows 3,904 · Provenance SYNTHETIC_OPERATIONAL · Key po_line_id

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| po_line_id | str | 0 | 3904 |
| po_id | str | 0 | 2765 |
| material_id | int64 | 0 | 112 |
| supplier_id | int64 | 0 | 49 |
| ordered_qty_kg | float64 | 0 | 259 |
| unit_price_inr | float64 | 0 | 1355 |
| promised_date | str | 0 | 1003 |
| status | str | 0 | 2 |
| data_source | str | 0 | 1 |

## synthetic/purchase_orders.csv
Rows 2,765 · Provenance SYNTHETIC_OPERATIONAL · Key po_id

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| po_id | str | 0 | 2765 |
| supplier_id | int64 | 0 | 49 |
| order_date | str | 0 | 156 |
| currency | str | 0 | 1 |
| data_source | str | 0 | 1 |

## synthetic/quality_inspections.csv
Rows 3,853 · Provenance SYNTHETIC_OPERATIONAL · Key inspection_id

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| inspection_id | str | 0 | 3853 |
| grn_id | str | 0 | 3853 |
| result | str | 0 | 2 |
| rejected_qty_kg | float64 | 0 | 60 |
| defect_type | str | 3794 | 4 |
| data_source | str | 0 | 1 |

## synthetic/routes.csv
Rows 49 · Provenance SYNTHETIC_OPERATIONAL · Key route_id

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| route_id | str | 0 | 49 |
| origin_location_id | str | 0 | 43 |
| destination_location_id | str | 0 | 1 |
| supplier_id | int64 | 0 | 49 |
| est_road_km | float64 | 0 | 43 |
| est_drive_days | float64 | 0 | 36 |
| distance_method | str | 0 | 1 |
| data_source | str | 0 | 1 |

## synthetic/shipments.csv
Rows 3,865 · Provenance SYNTHETIC_OPERATIONAL · Key shipment_id

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| shipment_id | str | 0 | 3865 |
| po_line_id | str | 0 | 3865 |
| origin_location_id | str | 0 | 43 |
| destination_location_id | str | 0 | 1 |
| transport_arranged_by | str | 0 | 3 |
| qty_kg | float64 | 0 | 259 |
| dispatch_date | str | 0 | 1022 |
| planned_arrival_date | str | 0 | 991 |
| actual_arrival_date | str | 12 | 1014 |
| status | str | 0 | 2 |
| data_source | str | 0 | 1 |

## synthetic/supplier_material_terms.csv
Rows 121 · Provenance SYNTHETIC_OPERATIONAL · Key material_id + supplier_id

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| material_id | int64 | 0 | 112 |
| supplier_id | int64 | 0 | 49 |
| unit_price_inr | float64 | 0 | 121 |
| moq_kg | int64 | 0 | 33 |
| lot_size_kg | int64 | 0 | 4 |
| monthly_capacity_kg | int64 | 0 | 79 |
| lead_time_days | int64 | 0 | 15 |
| incoterm | str | 0 | 3 |
| allocation_share | float64 | 0 | 19 |
| data_source | str | 0 | 1 |

## synthetic/supplier_performance_monthly.csv
Rows 1,580 · Provenance SYNTHETIC_OPERATIONAL · Key supplier_id + month

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| supplier_id | int64 | 0 | 49 |
| month | str | 0 | 36 |
| receipts | int64 | 0 | 17 |
| on_time_receipts | int64 | 0 | 14 |
| avg_late_days | float64 | 0 | 109 |
| received_qty_kg | float64 | 0 | 452 |
| rejected_qty_kg | float64 | 0 | 58 |
| data_source | str | 0 | 1 |

## synthetic/supplier_price_history.csv
Rows 1,452 · Provenance SYNTHETIC_OPERATIONAL · Key material_id + supplier_id + effective_from

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| material_id | int64 | 0 | 112 |
| supplier_id | int64 | 0 | 49 |
| effective_from | str | 0 | 12 |
| unit_price_inr | float64 | 0 | 1403 |
| data_source | str | 0 | 1 |

## synthetic/supplier_profile.csv
Rows 49 · Provenance SYNTHETIC_OPERATIONAL · Key supplier_id

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| supplier_id | int64 | 0 | 49 |
| country_assumed | str | 0 | 6 |
| city_fictional | str | 0 | 17 |
| location_id | str | 0 | 49 |
| sourcing_type | str | 0 | 2 |
| entry_port_id | str | 41 | 2 |
| nominal_lead_time_days | int64 | 0 | 15 |
| data_source | str | 0 | 1 |

## synthetic/trip_shipments.csv
Rows 3,270 · Provenance SYNTHETIC_OPERATIONAL · Key trip_id + shipment_id

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| trip_id | str | 0 | 3040 |
| shipment_id | str | 0 | 1793 |
| qty_kg | float64 | 0 | 60 |
| data_source | str | 0 | 1 |

## synthetic/vehicle_trips.csv
Rows 3,040 · Provenance SYNTHETIC_OPERATIONAL · Key trip_id

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| trip_id | str | 0 | 3040 |
| vehicle_id | str | 0 | 48 |
| origin_location_id | str | 0 | 27 |
| destination_location_id | str | 0 | 1 |
| dispatch_date | str | 0 | 753 |
| return_date | str | 15 | 868 |
| load_kg | float64 | 0 | 60 |
| capacity_kg | int64 | 0 | 4 |
| utilization_pct | float64 | 0 | 48 |
| loaded_km | float64 | 0 | 3027 |
| empty_km | float64 | 0 | 3028 |
| backhaul_flag | float64 | 0 | 2 |
| fuel_litres | float64 | 0 | 3027 |
| fuel_cost_inr | float64 | 0 | 3040 |
| toll_inr | float64 | 0 | 3039 |
| driver_cost_inr | int64 | 0 | 10 |
| other_cost_inr | float64 | 0 | 3040 |
| total_cost_inr | float64 | 0 | 3040 |
| data_source | str | 0 | 1 |

## synthetic/vehicles.csv
Rows 48 · Provenance SYNTHETIC_OPERATIONAL · Key vehicle_id

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| vehicle_id | str | 0 | 48 |
| vehicle_type | str | 0 | 4 |
| capacity_kg | int64 | 0 | 4 |
| kmpl_loaded | float64 | 0 | 4 |
| ownership | str | 0 | 2 |
| home_location_id | str | 0 | 1 |
| data_source | str | 0 | 1 |

## synthetic/weather_traffic_daily.csv
Rows 1,088 · Provenance SYNTHETIC_OPERATIONAL · Key date

| Column | Type | Nulls | Distinct |
|---|---|---:|---:|
| date | str | 0 | 1088 |
| region | str | 0 | 1 |
| rainfall_mm | float64 | 0 | 163 |
| traffic_index | float64 | 0 | 379 |
| data_source | str | 0 | 1 |
