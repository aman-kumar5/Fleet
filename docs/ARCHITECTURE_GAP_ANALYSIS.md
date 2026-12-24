# Architecture gap analysis

The current application is a modular Python prototype. API routes call an intelligence service and a SQLAlchemy repository. The database has master identities, dataset registry, inventory, consumption and supplier performance tables. The generator writes separate files from the frozen baseline.

The main integration gap is that generated runs are not ingested into the database. The current registry stores a version, snapshot date and hashes, while V2 additionally needs run identity, mode, generator version, seed and validation results. Existing master relationships are global and must retain their original identities.

The generator needs independently keyed random inputs and linked rejection, return and replacement records before scenario comparisons can be interpreted. Historical generation remains separate. PostgreSQL requires live verification beyond offline SQL and SQLite tests.

The planned frontend, forecasting, procurement optimization, quality, logistics, digital twin and local assistant require additional services and evidence. They remain unimplemented until their data and tests exist. The design handoff is recorded in `DESIGN_HANDOFF.md`.
