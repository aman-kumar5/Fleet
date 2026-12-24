# API documentation

Run the FastAPI application and open `/docs` for the current request and response schemas.

## Read endpoints

* `GET /health`
* `GET /api/v1/dashboard`
* `GET /api/v1/inventory` and `/inventory/{material_id}`
* `GET /api/v1/inventory/{material_id}/policy` with explicit lead time, review period and safety stock
* `GET /api/v1/suppliers`, `/suppliers/{supplier_id}` and `/suppliers/{supplier_id}/score`
* `GET /api/v1/materials`, `/materials/{material_id}`, `/materials/{material_id}/suppliers` and `/materials/{material_id}/dependency`
* `GET /api/v1/demand/models`, `/demand/{material_id}` and `/demand/{material_id}/forecast`
* `GET /api/v1/procurement`, `/procurement/{order_id}` and `/procurement/recommendations`
* `GET /api/v1/quality`, `/quality/inspections` and `/quality/suppliers/{supplier_id}`
* `GET /api/v1/fleet`, `/fleet/trips` and `/fleet/{vehicle_id}`
* `GET /api/v1/routes`, `/routes/{route_id}` and `/routes/optimization`
* `GET /api/v1/shipments`, `/shipments/{shipment_id}` and `/shipments/{shipment_id}/events`
* `GET /api/v1/disruptions` and `/disruptions/{event_id}`
* `GET /api/v1/simulations` and `/simulations/{run_id}`
* `GET /api/v1/assistant/sessions` and `/assistant/sessions/{session_id}`
* `GET /api/v1/monitoring/datasets`, `/monitoring/validation` and `/monitoring/models`

Use `dataset_version` to select a registered dataset. The default is the historical baseline. Historical operational evidence requires the separate evidence ingestion command. Some V2 views lack source tables and return NOT_AVAILABLE. List endpoints support bounded pagination and search where exposed in the schema.

## Requests

`GET /api/v1/procurement/recommendations` accepts material ID, required kilograms and deadline days for a constrained single-material review. Unknown qualification prevents a recommendation.

`GET /api/v1/routes/optimization` requires a route ID, shipment kilograms and departure date. It enumerates feasible single-load vehicle assignments using historical cost estimates.

`POST /api/v1/simulations` accepts a scenario, seed and optional prototype assumptions. Results are isolated from operational inventory.

`POST /api/v1/assistant/chat` accepts a message, dataset version and optional session ID. The local Ollama service must be available. Responses contain validated tool evidence.

Missing datasets return 404. Invalid inputs return 422. An unavailable local assistant returns 503.
