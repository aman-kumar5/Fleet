# Testing strategy

The baseline audit and original validator are executable today. The following tests are proposed for subsequent stages.

* Ingestion — schema, key uniqueness, null policy, provenance, immutable source hashes and reference integrity.
* Inventory — zero demand, zero stock, negative inputs, reservations, open orders, lead-time demand, safety stock and lot rounding.
* Production — BOM reconciliation, scrap and rework, stock-constrained issues and unmet demand.
* Procurement — MOQ, capacity, material compatibility, unqualified candidates and overdue orders.
* Logistics — partial receipts, quantity conservation, feasible vehicle loads and insufficient capacity.
* Forecasting — chronological splits, rolling-origin evaluation, baseline comparisons and no future features.
* Assistant — validated tool arguments, evidence-linked numbers, insufficient evidence and simulation labels.
* Simulation — fixed-seed reproducibility, scenario constraints and comparable random draws.
* Frontend — page navigation, filters, sorting, drill-downs, responsive layouts and provenance visibility.

Run tests with each change. Report failures without silently repairing source data.

The API tests use a test-only SQLite database with translated schemas. PostgreSQL SQL is generated offline. A live PostgreSQL migration and integration test remain required.
