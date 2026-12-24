# KOHLER SupplyChainIQ

An evidence-oriented supply-chain intelligence prototype. Master identities and listed relationships come from the supplied workbook. Operational data is synthetic and must not be presented as actual KOHLER performance.

## Current milestone

The repository includes a frozen baseline, audit reports, a versioned V2 generator, reconciliation tests, a PostgreSQL migration and initial supplier, inventory and dashboard APIs. The Figma desktop reference is linked in [Design handoff](docs/DESIGN_HANDOFF.md).

The frontend, trained models, optimization services and Ollama integration are not implemented. Live PostgreSQL integration remains to be verified in an environment with PostgreSQL available.

## Verify locally

Install the dependencies in a Python virtual environment using `python -m pip install -r requirements.txt`.

```text
python audit_tools/audit_dataset.py
python -m pytest tests audit_tools/test_data_access.py -q
python -m alembic upgrade head --sql
```

The SQL command renders PostgreSQL migration SQL without connecting to a server. API tests ingest the real supplied baseline into a test-only SQLite database and exercise the SQLAlchemy repositories.

## Generate a new V2 run

```text
python -m supplychainiq.generation.run --output data/generated/my_run --seed 42 --scenario BASELINE
```

Choose a new output directory for each run. Available scenarios include HIGH_DEMAND, SUPPLIER_DISRUPTION, TRANSPORT_DISRUPTION, QUALITY_ISSUE, FUEL_COST_INCREASE and COMBINED_DISRUPTION. Configuration can be supplied with `--config path.json`. See [Simulation methodology](docs/SIMULATION_METHODOLOGY.md).

The checked runs are `data/generated/v2_2_1_baseline_seed42` and `data/generated/v2_2_1_combined_seed42`. Earlier generated directories are superseded development runs. Use the 2.2.1 runs for review.

## PostgreSQL and API

Set `POSTGRES_PASSWORD` for the local Compose database and set `DATABASE_URL` to its SQLAlchemy PostgreSQL URL using the psycopg driver. Then run

```text
docker compose up -d postgres
python -m alembic upgrade head
python -m supplychainiq.db.ingest
python -m uvicorn supplychainiq.api:app --reload
```

The API documentation is available at `http://localhost:8000/docs`. The initial ingestion loads the historical baseline. V2 ingestion is planned.

## Documentation

* [Project audit](docs/PROJECT_AUDIT.md)
* [Data audit](docs/DATA_AUDIT.md)
* [Data dictionary](docs/DATA_DICTIONARY.md)
* [Data semantics](docs/DATA_GENERATION_SEMANTICS.md)
* [Database schema](docs/DATABASE_SCHEMA.md)
* [API documentation](docs/API_DOCUMENTATION.md)
* [Implementation roadmap](docs/IMPLEMENTATION_ROADMAP.md)
