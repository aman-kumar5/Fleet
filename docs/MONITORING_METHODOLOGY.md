# Monitoring methodology

## Current state

**Status: Partially implemented.** The API exposes registered dataset versions, validation/reconciliation results, source hashes and current model readiness. Validation details reflect dataset registration metadata. Model status reports evaluation on demand and explicitly marks persisted evaluations false.

## Existing screens and endpoints

The monitoring page renders dataset registry, model readiness and selected-version validation. Endpoints are `GET /api/v1/monitoring/datasets`, `GET /api/v1/monitoring/validation` and `GET /api/v1/monitoring/models`.

## Missing persisted evidence

The application does not yet record pipeline start/end, status, row counts, rejected rows, error details or per-run validation. Model evaluation history is not persisted. There are no drift alerts. The current page must not imply that readiness is based on a history that is not stored.

## Next methodology

Persist immutable pipeline and evaluation runs with IDs, version, source hashes, time windows, counts, status and errors. Add freshness and provenance coverage only when their reference timestamps and expected sources are defined. Measure data drift, prediction drift and performance deterioration separately. Require a suitable reference window and sample size before producing alerts.
