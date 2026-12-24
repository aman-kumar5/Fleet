# Implementation roadmap

1. **Audit** — baseline verified, architecture and design gaps documented.
2. **Contracts** — document versioned data semantics and configurable assumptions. Review unresolved business policy with domain owners.
3. **Generator V2** — separate deterministic production-driven runs, inventory and reservation ledgers, quantity-conserving shipment events and reconciliation.
4. **Database and API** — PostgreSQL schemas, migrations, ingestion, repositories and tested supplier and inventory reads.
5. **Core intelligence** — supplier scoring, material views, inventory policy, evaluated forecasts, procurement and quality.
6. **Logistics** — fleet analytics, feasible assignments, shipment events, disruptions and isolated scenario simulation.
7. **Frontend** — implement all Figma routes with actual API data and deliberate responsive behavior.
8. **Assistant** — local Qwen via Ollama, validated tools, evidence references and calculation explanations.
9. **Integration** — monitoring, Playwright coverage, performance checks and deployment documentation.

Run relevant tests at each stage. Keep unfinished capabilities explicitly unavailable.

## Current status

Audit and prototype contracts are documented. V2 baseline and combined runs passed reconciliation. The initial migration, ingestion and supplier/inventory reads are implemented and tested with a test-only database. Live PostgreSQL integration, linked replacement handling and paired random draws remain open. Domain approval is required before treating prototype assumptions as operating policy.
