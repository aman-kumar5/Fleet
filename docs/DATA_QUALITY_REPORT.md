# Data quality report

The original validator passes 20 checks and the extended baseline audit passes 92. Results and failed-record examples for any failed checks are in `reports/data_quality_summary.csv`, `reports/anomaly_report.csv` and `reports/dataset_audit.json`. The JSON includes per-column types, null counts, ranges and duplicate counts. Empty values in actual arrival dates, optional port IDs and defect types can be expected.

Passing checks cover the supplied keys, foreign keys, selected quantities, ledger totals, event ordering, capacity and MOQ. They do not validate missing business concepts. The highest-priority gaps are recorded in `reports/issue_register.csv`.

## Cover calculation

Use available inventory = on-hand minus reserved. Inventory position = available plus outstanding inbound quantity, with reservations deducted once. Cover = available divided by mean daily demand across all calendar days in the selected window. Do not substitute issued quantity for demand. Zero demand yields undefined cover and an explicit no-demand status.

At 23 December 2026, the 28-day calendar-demand count below 10 days is 35 using available stock. The corresponding on-hand count is 27. Averaging only recorded demand rows gives 42 on-hand. The 29 figure in the blueprint remains unverified.

## Limits of evidence

The baseline has 8 zero-on-hand materials at the snapshot. These are simulated conditions. The source has no historical reservation ledger or actual product completion records, so historical available stock and production fulfillment cannot be fully verified.

## Non-destructive corrections

`derived/provenance_v1` contains a corrected review-flag provenance label and candidate metadata. The transformation log records input and output hashes. `derived/inventory_v1/inventory_cover.csv` contains a versioned 7, 28 and 56-day view using the stated available-stock formula. No source files were changed.

Run `python -m audit_tools.export_inventory_view` to reproduce the view. The inventory and data-access test suites each pass five tests.
