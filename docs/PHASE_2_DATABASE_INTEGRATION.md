# Phase 2 — PostgreSQL and database integration

## Local setup

Install the Python dependencies from `requirements.txt`. Set `POSTGRES_PASSWORD` and `DATABASE_URL` in your local environment. Use the `postgresql+psycopg` SQLAlchemy driver and matching connection details from `compose.yaml` or `docker-compose.yml`, as applicable. Keep credentials outside the repository.

```text
docker compose up -d postgres
python -m alembic upgrade head
python -m supplychainiq.db.ingest --report reports/ingestion/baseline.json
python -m supplychainiq.db.ingest_evidence --report reports/ingestion/evidence.json
python -m supplychainiq.generation.run --output data/generated/my_run --seed 42 --scenario BASELINE
python -m supplychainiq.db.ingest_v2 --run data/generated/my_run --version v2-my-run --report reports/ingestion/my-run.json
```

Use a new output folder for each generation. Historical master ingestion must precede V2 ingestion. The evidence command adds the historical operational artifacts separately. Running an identical import again returns SKIPPED. Changed content under an existing version is rejected. Each import runs within one transaction.

## Storage and provenance

The implemented schemas are master, inventory, intelligence, governance, simulation and assistant. Production, procurement, quality, logistics and fleet records currently live in versioned governance artifact rows. Typed projections support the implemented inventory, demand and supplier queries. Separate domain tables remain an option when verified query requirements justify them.

The registry records source and output hashes, dataset version, run ID, mode, generator version, seed, validation and reconciliation status. V2 reconciliation is recalculated from the CSVs before insertion and the individual checks are retained in registry details and included in the ingestion report. Historical data has no generator version or seed. Historical open inbound is unverified. V2 receipt data lacks promised arrival dates, so on-time counts are stored as NULL and exposed as unknown.

Migration 0005 backfills available registry metadata and monthly supplier projections from existing V2 artifacts. Legacy metadata that was never recorded remains unknown. The downgrade to 0004 cannot represent unknown on-time counts and will fail if NULL values exist. Existing malformed V2 artifacts with unresolved supplier references can also prevent the upgrade. Review and correct those records before retrying.

## Reporting

The CLI prints JSON and optionally writes it to `--report`. Counts describe source rows for the historical baseline and artifact rows for evidence and V2. Typed projections are excluded to avoid counting the same source twice. Existing master rows are counted as skipped. An import does not update an existing dataset. Validation failures abort the import and report an unknown rejection count when the number of invalid rows cannot be established. Database errors roll back the transaction and propagate to the caller.

## Verification

```text
python -m pytest -q
python -m alembic upgrade head --sql
python scripts/run_postgres_integration.py
```

Set `PG_BIN` to the PostgreSQL 16 executable directory for the integration runner. It creates and removes a disposable cluster and runs the PostgreSQL test against it. Ordinary pytest runs skip the integration test unless a disposable test URL is configured.

The live test upgrades through 0004 to 0005 with a legacy V2 fixture, checks backfilled metadata and projections, imports the historical baseline and evidence, imports V2 2.2.1 and a generated 2.3.0 run, repeats imports, queries repositories, and checks constraints, indexes and rollback. PostgreSQL 16 and the ordinary Python test suite were verified during Phase 2. The generated reconciliation checks validate the supplied artifacts; they do not establish real-world operational accuracy.
