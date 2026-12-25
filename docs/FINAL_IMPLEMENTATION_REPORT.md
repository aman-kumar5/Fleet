# Implementation report

## Delivery status

The database-backed backend and responsive frontend have been implemented and tested as a prototype. Phase 6.1 reviewed supplied desktop overview screenshots and fixed the dashboard's hierarchy. The Figma source remains inaccessible to the connected account, so exact visual parity and mobile reference parity remain unverified.

## Initial state

Commit `482efb0` contained the frozen baseline, V2 generator, one migration, historical ingestion and initial dashboard, inventory and supplier APIs. There was no frontend. The initial suite passed 20 tests and 7 subtests. The baseline audit passed 92 checks across 32 CSVs.

## Changes and evidence

* Generator 2.3.0 records linked rejection, return and replacement events. Original PO quantities remain separate from replacement quantities. Event-keyed random streams pair matching inputs across scenarios.
* Full-size baseline, repeat and combined runs passed 35 reconciliation checks each. Baseline CSV hashes matched across repeats. The report is in `reports/generation_reconciliation/v2_3_seed42.json`. Frozen inputs were preserved.
* Migrations 0002 through 0004 add artifact storage, isolated scenario results and assistant sessions. V2 ingestion verifies hashes and reconciliation, preserves rows and creates typed inventory and demand projections. Historical evidence has a separate import.
* Material, demand, procurement, quality, fleet, route, shipment, disruption and monitoring views were added. Supplier scores disclose missing components. Procurement respects unknown qualification. Route optimization covers a single load.
* Statistical forecasts compare seasonal naive, level smoothing, Croston SBA and TSB using chronological holdouts. Each available forecast spans 91 days. LightGBM and calibrated intervals remain open.
* Scenario comparisons run against frozen inputs and write only isolated results. The assistant uses validated business tools and deterministic answer summaries.
* The installed `qwen3.5:9b` model was verified with a real local inventory tool call.
* The frontend provides 14 responsive routes using React, TypeScript, Tailwind, shared shadcn-style controls, Recharts and a locally bundled Leaflet map. Tables support filtering, sorting and evidence sheets. Scenario comparisons and assistant tool evidence are interactive.

## Verification

| Check | Result |
|---|---|
| Baseline audit | 32 CSVs, 92 checks, zero failures |
| Python regression suite at original Phase 6 report | 32 passed, 1 skipped, 7 subtests passed |
| Python regression suite at next-phase audit | 45 passed, 1 skipped, 11 subtests passed |
| PostgreSQL 16 | Disposable instance, all migrations, historical and V2 ingestion, repeat ingestion, repository queries, constraints and rollback passed |
| Offline migration SQL | Generated successfully |
| Qwen tool calling | Live inventory tool call passed |
| Frontend production build at original Phase 6 report | Passed with large-chunk warnings |
| Frontend production build after Phase 6.1 | Passed without large-chunk warning. Entry 407 KB, charts 461 KB, map 265 KB uncompressed. |
| Playwright at original Phase 6 report | 60 passed, 3 skipped across desktop, tablet and mobile; separate live Qwen evidence test passed |
| Playwright after Phase 6.1 dashboard correction | 73 passed, 5 skipped across desktop, tablet and mobile |
| Live Ollama inventory browser evidence | Standalone validation passed. Isolated desktop tool and evidence browser test passed in 38.1 seconds after an earlier transient service-unavailable response. |

The PostgreSQL test took approximately 13 seconds on the final observed run, excluding startup. Full V2 ingestion preserves more than 150,000 artifact rows. This is a local prototype observation, not a throughput benchmark.

## Module status

| Module | Status | Verification | Remaining work |
|---|---|---|---|
| Baseline | Implemented and tested | Hash audit | Preserve archive |
| Generator V2 | Implemented and tested | Full runs and lifecycle tests | Domain policy approval |
| PostgreSQL | Implemented and tested | Live PostgreSQL 16 | Production deployment validation |
| Ingestion | Implemented and tested | Historical and V2 repeat tests | Higher-volume storage design |
| Supplier APIs | Implemented and tested | Database-backed API tests | Approved qualification and complete scoring evidence |
| Inventory APIs | Implemented and tested | Window and policy tests | Confirmed historical inbound |
| Intelligence | Partially implemented | Forecast and constraint tests | LightGBM, intervals, approved sourcing and persisted evaluations |
| Logistics | Partially implemented | Evidence views and single-load assignment tests | Multi-stop optimization and live transport feeds |
| Frontend | Prototype implemented | 14 routes and interaction tests at desktop and mobile widths | Compare with approved Figma frames, review tablet layouts |
| AI Assistant | Implemented and tested | Local Qwen tool call and validation tests | Broader conversational evaluation |
| Monitoring | Partially implemented | Dataset and validation endpoints | Persisted model evaluation, drift and pipeline history |

## Files

New implementation includes `db/ingest_v2.py`, `db/ingest_evidence.py`, `generation/random_inputs.py`, `forecasting.py`, `scoring.py`, `optimization.py`, `operations.py`, `operations_api.py`, `simulations.py` and `assistant.py` under `supplychainiq`. New migrations, verification scripts, tests and reconciliation reports accompany these modules.

Existing API, services, repository, models, ingestion and generator modules were modified. The README and design, database, API, simulation, forecasting and assistant documentation were updated. The frozen baseline and checked 2.2.1 runs were preserved.

## Decisions and limitations

Supplier qualification is unknown. Prototype score weights, BOM allowances, replacement limits, cost estimates and cover thresholds require domain-owner approval. Historical inbound remains unverified. Simulation uses one paired seed and provides no confidence interval. No live GPS feed or operational order placement is connected.

The connected Figma integration cannot read the linked source file. The user supplied three desktop overview screenshots. Their first-pass comparison is documented in [FIGMA_VISUAL_REVIEW.md](FIGMA_VISUAL_REVIEW.md). Full-resolution frame and mobile review remain pending. Large chunk warnings were resolved by Phase 6.1 route/chart splitting and lower-resolution map geography. Representative device performance has not been benchmarked.

## Run commands

Install dependencies, configure `POSTGRES_PASSWORD` and `DATABASE_URL` in the local environment, then run

```text
python -m pip install -r requirements.txt
docker compose up -d postgres
python -m alembic upgrade head
python -m supplychainiq.db.ingest
python -m supplychainiq.db.ingest_evidence
python -m uvicorn supplychainiq.api:app --reload
```

Start Ollama separately for chat. Use `python -m pytest -q` for regression tests. Set `PG_BIN` to the PostgreSQL 16 binary directory and run `python scripts/run_postgres_integration.py` for the disposable database test. Run `python -m scripts.verify_ollama` with the local model available.

For the frontend, run `npm ci` and `npm run dev` from `frontend`. Open http://localhost:5173. Run `npm run build` and `npm run test:e2e` there to verify the interface. See the README for disposable demo and live assistant test settings.
