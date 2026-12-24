# Target architecture

Use one Python modular monolith with domain services, repositories and FastAPI routers. PostgreSQL is the operational store. Alembic owns schema changes. Versioned file outputs remain the reproducible data-generation record.

Proposed layout

```text
supplychainiq/
  inventory.py
  generation/
  domains/
  repositories/
  api/
  db/
  models/
  assistant/
frontend/
  src/app/
  src/components/
  src/features/
  src/lib/
  src/tokens/
alembic/
data/processed/
data/generated/
data/exports/
data/run_metadata/
tests/
```

Flow from immutable source through staging, validation and transformation to the operational database. Business services expose deterministic calculations and evaluated analytical outputs. API routers return typed responses with provenance. The frontend consumes these responses. The assistant calls the same business services through validated tools.

Frontend routes correspond to the 14 screens in the design handoff. Shared components include AppShell, Sidebar, PageHeader, KpiCard, DataTable, ChartCard, InsightPanel, EvidencePanel, ApprovalDialog and DataProvenanceBadge. Use a drawer on mobile and a collapsible rail on tablet.
