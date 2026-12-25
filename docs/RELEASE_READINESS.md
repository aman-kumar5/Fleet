# Release readiness

## Current decision

**Status: Not implemented.** The application is a stakeholder-reviewable prototype. The local demo, APIs, synthetic evidence, single-load route estimator and scenario results have documented boundaries. Production deployment has not been verified.

## Verified

- Baseline audit: 32 CSV files, 92 checks, zero failures.
- Python: 45 passed, 1 skipped, 11 subtests passed.
- Disposable PostgreSQL migration and ingestion integration passed.
- Frontend production build passed with split entry, chart and map chunks.
- Playwright responsive suite passed 73 with 5 expected skips after the dashboard correction.
- Targeted dashboard assertions passed at desktop, tablet and mobile in the full suite.
- Local Ollama inventory tool check and separate browser evidence test passed.

## Open release gates

- No approved supplier qualification, confirmed historical inbound or planning policies are supplied.
- No actual production feeds, live GPS, traffic, or order-execution workflow are connected.
- Multi-stop routing, multi-seed scenario variability, persisted forecast evaluation and persisted pipeline history are absent.
- The 16-case assistant evaluation harness is not implemented.
- Full-resolution Figma and mobile references remain inaccessible to the connected Figma account. Three overview screenshots support first-pass review only.
- API/database/device performance benchmarks, security review and target deployment/backup validation remain to be completed.

## Environment and run documentation

Existing environment and startup steps are in the [README](../README.md). The local verification path uses PostgreSQL 16, Alembic, the historical/evidence ingestion commands, the FastAPI application, Vite, Playwright and local Ollama. A deployment environment, secret management and recovery process must be specified before any production-readiness claim.
