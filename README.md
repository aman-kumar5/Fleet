# KOHLER SupplyChainIQ

An evidence-oriented supply-chain intelligence prototype. The frozen workbook supplies master identities and listed relationships. Operational quantities, events and locations are synthetic.

## Run the control tower

Start the backend as described below. In another terminal, install and start the frontend.

    cd frontend
    npm ci
    npm run dev

Open http://localhost:5173. Vite proxies API requests to port 8000. The 14 responsive routes share navigation, typography, status indicators, tables, charts and evidence sheets. The interface labels prototype data and uses a locally bundled geographic map.

For a disposable demonstration database, set PG_BIN to the PostgreSQL 16 executable directory and run `python -m scripts.run_demo` from the repository root after installing frontend dependencies. Stop it with Ctrl+C. This imports historical data into a temporary cluster and starts both servers.

## Run the backend

Create a Python environment and install the declared dependencies.

```text
python -m pip install -r requirements.txt
```

Set `POSTGRES_PASSWORD` to a local password and `DATABASE_URL` to the matching SQLAlchemy URL using the `postgresql+psycopg` driver. Keep credentials outside the repository. Then run

```text
docker compose up -d postgres
python -m alembic upgrade head
python -m supplychainiq.db.ingest
python -m supplychainiq.db.ingest_evidence
python -m uvicorn supplychainiq.api:app --reload
```

Open `http://localhost:8000/docs` for the API. The evidence ingestion step imports historical operational records for logistics, quality and procurement views.

## Generate and ingest V2

Choose a new output directory for each run.

```text
python -m supplychainiq.generation.run --output data/generated/my_run --seed 42 --scenario BASELINE
python -m supplychainiq.db.ingest_v2 --run data/generated/my_run --version v2-my-run --report reports/ingestion/my-run.json
```

Select the registered version with the `dataset_version` query parameter. Ingestion validates source hashes, output hashes and reconciliation before writing. Historical master ingestion must run first. Repeating the same ingestion is safe.

## Local assistant

Start Ollama with the installed `qwen3.5:9b` model. Set `OLLAMA_MODEL` and `OLLAMA_URL` if your local configuration differs. The chat endpoint uses validated business tools and returns evidence-backed answers. It cannot place orders.

## Verification

From `frontend`, run `npm run build` and `npm run test:e2e`. Playwright starts or reuses the local demo. Set `PLAYWRIGHT_CHROME=1` to use installed Chrome, and provide `PG_BIN` if the demo must start its own database. Set `RUN_OLLAMA_E2E=1` with Ollama running to exercise the live assistant evidence test.

```text
python audit_tools/audit_dataset.py
python -m pytest -q
python -m alembic upgrade head --sql
python -m scripts.verify_generation --report reports/generation_reconciliation/v2_3_seed42.json
python -m scripts.verify_ollama
```

The PostgreSQL integration test requires a disposable instance. Set `PG_BIN` to a PostgreSQL 16 executable directory and run `python scripts/run_postgres_integration.py`. The script initializes, starts and stops its own temporary cluster. Normal pytest runs skip that test without a configured instance.

## Status

The backend and responsive control tower are implemented as a prototype. The frontend follows the written design handoff. Approved Figma frames or screenshots are still needed to verify visual parity. See [the implementation report](docs/FINAL_IMPLEMENTATION_REPORT.md), [known limitations](docs/KNOWN_LIMITATIONS.md) and [the roadmap](docs/IMPLEMENTATION_ROADMAP.md).

## References

* [Implementation verification](docs/IMPLEMENTATION_VERIFICATION.md)
* [Phase 2 database integration](docs/PHASE_2_DATABASE_INTEGRATION.md)
* [Phase 3 API foundation](docs/PHASE_3_API_FOUNDATION.md)
* [Phase 4 core intelligence](docs/PHASE_4_CORE_INTELLIGENCE.md)
* [Phase 5 logistics and Digital Twin](docs/PHASE_5_LOGISTICS_DIGITAL_TWIN.md)
* [Phase 6 frontend review](docs/PHASE_6_FRONTEND_REVIEW.md)
* [Project status and Phase 6.1 implementation plan](docs/PROJECT_STATUS_AND_PLAN_PHASE_6_1.md)
* [Next phase repository audit](docs/NEXT_PHASE_AUDIT.md)
* [Next phase task register](docs/NEXT_PHASE_TASK_REGISTER.md)
* [Figma visual review](docs/FIGMA_VISUAL_REVIEW.md)
* [Business evidence governance](docs/BUSINESS_EVIDENCE_GOVERNANCE.md)
* [ML evaluation report](docs/ML_EVALUATION_REPORT.md)
* [Simulation evaluation report](docs/SIMULATION_EVALUATION_REPORT.md)
* [Logistics constraints](docs/LOGISTICS_CONSTRAINTS.md)
* [Monitoring methodology](docs/MONITORING_METHODOLOGY.md)
* [Assistant evaluation](docs/ASSISTANT_EVALUATION.md)
* [Performance report](docs/PERFORMANCE_REPORT.md)
* [Release readiness](docs/RELEASE_READINESS.md)
* [Next-phase implementation report](docs/NEXT_PHASE_IMPLEMENTATION_REPORT.md)
* [Defect register](docs/DEFECT_REGISTER.md)
* [Data audit](docs/DATA_AUDIT.md)
* [Generation semantics](docs/DATA_GENERATION_SEMANTICS.md)
* [Simulation methodology](docs/SIMULATION_METHODOLOGY.md)
* [Design handoff](docs/DESIGN_HANDOFF.md)
* [Implemented design system](docs/DESIGN_SYSTEM.md)
