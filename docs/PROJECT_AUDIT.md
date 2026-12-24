# Project audit

This inventory describes the workspace at the start of the engineering phase. The V2 generator, migration and initial APIs were subsequently implemented. See the roadmap and README for current status.

## Existing implementation

The workspace contains the original archive, extracted immutable baseline, a project blueprint, audit scripts, derived provenance and inventory views, ten unit tests, and Figma desktop designs. No frontend application, backend API, database migrations, trained models or running assistant exists in this workspace.

The baseline has 32 CSVs, 112 materials, 49 listed suppliers and 121 listed relationships. The original 20 checks and 92 extended structural checks pass. The semantic findings in [DATA_AUDIT.md](DATA_AUDIT.md) remain open. Baseline file hashes are recorded in `reports/baseline_hashes.json`.

## Reuse and gaps

| Area | State | Action |
|---|---|---|
| Source archive and master | Preserved | Retain IDs and hashes |
| Historical generator | Working baseline | Keep unchanged; add a separate V2 |
| Audit and provenance | Working | Reuse reports and derived overlays |
| Inventory | Partial | Extend deterministic calculations and test policy inputs |
| Database and APIs | Missing | Introduce one PostgreSQL-backed modular monolith |
| Forecasting and optimization | Missing | Add evaluated models and feasible recommendations incrementally |
| Frontend | Figma desktop reference only | Implement after data and API foundation |
| Assistant | Design only | Integrate local Qwen through validated business tools |

## Visual comparison

The Figma desktop reference uses a navy rail, teal actions, light surfaces, KPI summaries, analytical panels, evidence panels and tables. No existing UI code is available for a rendered comparison. See [DESIGN_HANDOFF.md](DESIGN_HANDOFF.md) for screen nodes and responsive requirements. Figma prototype interactions and mobile frames remain incomplete.

## Risks

* Supplier listing does not establish qualification. No real supplier qualification is available.
* BOM, scrap, rework, allocations and reservation timing require domain review. Prototype defaults must remain configurable.
* Simulated routes are estimated distances. No GPS history or real-time ETA exists.
* A passed structural audit does not establish business realism.
* No PostgreSQL server or Docker command was found during the initial environment inspection.
