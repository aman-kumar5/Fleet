# Database schema

Migrations `0001_foundation` through `0005_registry_metadata` create and evolve the implemented PostgreSQL schemas.

| Schema | Tables |
|---|---|
| governance | dataset_registry, dataset_artifact_rows |
| master | materials, suppliers, material_suppliers, material_attributes |
| inventory | inventory_snapshots, material_consumption |
| intelligence | supplier_performance |
| simulation | scenario_runs |
| assistant | sessions |

Master identities retain supplied IDs. The registry records source hashes, mode, run ID, generator version, seed, validation and reconciliation status. Historical evidence and V2 artifacts are preserved as versioned JSON rows. Inventory, demand and monthly supplier performance have typed projections for queries. V2 on-time receipt counts remain unknown when no promised arrival date exists. This is a prototype storage choice. High-volume operational workloads will need normalized domain tables and measured indexing.

Scenario results and assistant conversations use separate schemas. Unverified inbound is excluded from inventory position. The disposable PostgreSQL integration test executes the migrations and checks ingestion, repeat ingestion, foreign keys, indexes, duplicate keys and rollback.

See [Phase 2 database integration](PHASE_2_DATABASE_INTEGRATION.md) for commands, reporting and migration limitations.
