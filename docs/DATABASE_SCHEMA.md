# Database schema

Migrations `0001_foundation` through `0004_assistant_sessions` create the implemented PostgreSQL schemas.

| Schema | Tables |
|---|---|
| governance | dataset_registry, dataset_artifact_rows |
| master | materials, suppliers, material_suppliers, material_attributes |
| inventory | inventory_snapshots, material_consumption |
| intelligence | supplier_performance |
| simulation | scenario_runs |
| assistant | sessions |

Master identities retain supplied IDs. The registry records source hashes and dataset metadata. Historical evidence and V2 artifacts are preserved as versioned JSON rows. Inventory and demand have typed projections for queries. This is a prototype storage choice. High-volume operational workloads will need normalized domain tables and measured indexing.

Scenario results and assistant conversations use separate schemas. Unverified inbound is excluded from inventory position. The disposable PostgreSQL integration test executes the migrations and checks ingestion, repeat ingestion, foreign keys, indexes, duplicate keys and rollback.
