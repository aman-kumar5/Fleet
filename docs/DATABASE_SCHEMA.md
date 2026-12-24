# Database schema

Migration `0001_foundation` creates the implemented PostgreSQL foundation.

| Schema | Tables |
|---|---|
| governance | dataset_registry |
| master | materials, suppliers, material_suppliers, material_attributes |
| inventory | inventory_snapshots, material_consumption |
| intelligence | supplier_performance |

Master IDs and relationship pairs retain source identities. Derived rows carry dataset versions. Snapshots retain inbound basis and nullable backorders. An unverified open quantity does not establish confirmed inbound, so the API leaves inventory position unavailable when required inputs are unknown.

The migration includes material/date and supplier/month indexes. Additional schemas for production, procurement, quality, logistics, fleet, simulation and assistant remain planned. See [DATABASE_DESIGN.md](DATABASE_DESIGN.md).

Only the historical baseline is currently ingested. V2 run files are validated separately and require a future ingestion migration and adapter.
