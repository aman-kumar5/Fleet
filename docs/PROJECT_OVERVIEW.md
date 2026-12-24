# Project overview

SupplyChainIQ is a prototype for material, sourcing, inventory and transport intelligence. The workspace currently contains a preserved dataset baseline, audit tools, non-destructive provenance overlays, deterministic inventory calculations and a Figma desktop design.

The baseline has 112 materials, 49 listed suppliers and 121 relationships. Operational data is synthetic. The 20 additional candidates are unqualified and restricted to hypothetical scenarios.

The frontend, model training, optimization and Ollama integration remain unimplemented. The workspace includes a V2 generator, PostgreSQL migration and initial FastAPI reads. PostgreSQL SQL was rendered offline and API tests used a test-only SQLite database. Live PostgreSQL integration remains unverified. See [design handoff](DESIGN_HANDOFF.md), [audit](DATA_AUDIT.md) and [simulation methodology](SIMULATION_METHODOLOGY.md).
