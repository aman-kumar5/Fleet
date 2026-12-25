# Phase 3 — Backend API foundation

## Scope

The existing FastAPI application already exposed the requested route groups. Phase 3 strengthens their response contracts and tests while retaining the current frontend response fields. The read path uses routers, intelligence and operations services, and the SQLAlchemy snapshot repository. Dashboard and inventory policy calculations live in the intelligence service.

## API conventions

Most dataset-backed reads accept `dataset_version`, defaulting to `baseline-2026-12-23`. Responses identify the selected dataset and snapshot. List responses include `total`, `limit`, `offset` and `items`. Operational evidence lists support `q`, `sort` and `descending`. Supported sort fields vary by route. Missing sort values appear last.

Typed responses include a UTC `generated_at` timestamp. This is response generation time, and the snapshot date describes the data. Errors include a readable `detail` and a machine-readable `code`. Request validation also includes field locations and messages.

Inventory uses available stock and calendar-day demand windows. Historical open inbound remains unverified. Missing supplier performance remains null. Qualification is unknown without approved evidence. V2 receipt outcomes are reported separately from inspection metrics, which remain unavailable where no inspections were generated. Fleet and route views likewise require their corresponding source artifacts.

## Routes

The API exposes health, dashboard, inventory, suppliers, materials, demand, procurement, quality, fleet, routes, shipments, disruptions, simulations, monitoring and assistant groups. Open `/docs` for the full typed route and parameter reference.

Simulation runs use frozen source inputs and persist their own results. They do not modify the active dataset. Assistant chat requires the configured local Ollama model. Its live availability is reported through the existing error response when unavailable.

## Verification

Run `python -m pytest -q` for the full Python suite. The Phase 3 contract tests load historical evidence into a test database and cover list sorting, pagination, details, metadata, missing datasets, validation errors and unavailable evidence. The existing PostgreSQL integration runner remains available through `python scripts/run_postgres_integration.py` with `PG_BIN` configured.

Phase 3 verification passed 37 Python tests and 7 subtests, with the separately configured PostgreSQL test skipped in the ordinary run. The frontend production build passed. Playwright passed 67 tests and skipped 5 across desktop, tablet and mobile against a separately managed PostgreSQL demo. Live Ollama testing was skipped because the opt-in setting was not enabled. The first Playwright run completed its cases but stalled during demo teardown. The successful rerun used a separately managed demo, which was then stopped.

## Limitations

Some evidence payloads use typed envelopes with flexible record dictionaries because the source artifacts have different schemas. Operational lists currently load versioned artifacts into memory before filtering and pagination. Production-scale querying will require measured database projections and query-level pagination. Prototype scoring, forecasting and simulation assumptions still need domain approval.
