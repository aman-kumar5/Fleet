# API implementation plan

## Implemented

The following reads use the migrated database and the verified historical baseline.

* `GET /health`
* `GET /api/v1/dashboard`
* `GET /api/v1/inventory` and `GET /api/v1/inventory/{material_id}`
* `GET /api/v1/suppliers` and `GET /api/v1/suppliers/{supplier_id}`

List reads support search, sorting, pagination and dataset version. Inventory supports 7, 28 and 56-day calendar windows and cover-state filtering. Dates without a snapshot return 404. Unknown qualification and unverified inbound are explicit.

API tests exercise actual baseline ingestion and SQLAlchemy queries using a test-only SQLite connection. PostgreSQL DDL has been generated offline. A live PostgreSQL migration and integration test remain outstanding.

## Planned

The following are planned API groups. Endpoints become available only after implementation and tests.

| Group | Initial reads | Service |
|---|---|---|
| dashboard | `GET /api/v1/dashboard` | Aggregate snapshot metrics |
| suppliers | `GET /api/v1/suppliers`, `GET /api/v1/suppliers/{id}` | Listed relationships and performance |
| materials | `GET /api/v1/materials`, `GET /api/v1/materials/{id}` | Identity, stock and dependency |
| inventory | `GET /api/v1/inventory/{material_id}` | Availability, cover and calculation basis |
| demand | `GET /api/v1/demand/{material_id}` | History and evaluated predictions |
| procurement | `GET /api/v1/procurement` | Orders and reviewable recommendations |
| quality | `GET /api/v1/quality` | Receipt and inspection evidence |
| fleet / routes / shipments | Domain list and detail reads | Simulated transport evidence |
| disruptions / simulations | Event reads and isolated scenario runs | Scenario service |
| assistant | Conversation and evidence-backed tool responses | Local model orchestration |
| monitoring | Dataset and model status | Validation and evaluation registry |

List responses support bounded pagination, sorting and filters. Responses include snapshot date, provenance and dataset version. Use typed schemas and explicit unavailable states. Routers call services, which call repositories.
