# Business evidence and policy governance

## Current state

**Status: Awaiting business approval.** The application preserves supplied master identities and listed supplier relationships. A listing proves a recorded relationship only. It does not prove approved sourcing. Current qualification is UNKNOWN where evidence is absent, and current sourcing logic rejects UNKNOWN qualification.

Inventory position excludes historical inbound that cannot be confirmed. Inbound semantics and prototype planning assumptions are described in [data generation semantics](DATA_GENERATION_SEMANTICS.md).

## Evidence contract proposed for review

The next qualification evidence record should carry supplier ID, optional material ID, status, approval authority, effective date, expiration date, evidence reference, import source, dataset version, review timestamp, and notes. Each import should retain an immutable import run ID and source hash.

The next inbound evidence record should carry purchase order and line references, supplier and material IDs, quantity and unit, status, event date, source reference, dataset version, import run ID and update timestamp.

## Validation requirements

- Validate supplier, material, purchase-order and line references.
- Validate positive or nonnegative quantities and known units.
- Validate date order and status transitions.
- Detect duplicate evidence keys and overlapping contradictory qualification records.
- Preserve previous approval records and report conflicts instead of overwriting.
- Expose qualification and inbound evidence as unavailable when the source or import is absent.
- Keep all evidence scoped to an explicit dataset version and applicable date.
- Exclude planned or unverified inbound from confirmed inventory position.

## Proposed vocabulary

The engineering prompt lists APPROVED, NOT_QUALIFIED, EXPIRED, PENDING_REVIEW, UNKNOWN and SUSPENDED. Business owners must confirm the production vocabulary, effective-date behavior, precedence, approval authority and conflict policy before records can establish procurement eligibility. No qualification records or production values are inferred from performance scores.

## Planning policy dependencies

Planning owners must define owners, versions, effective dates and approval states for BOM allowances, scrap, rework, demand windows, safety stock, lead-time treatment, reservations, backorders, MOQ, lot sizes, thresholds, replacement handling and cost assumptions.

## Implementation boundary

The current API returns UNKNOWN and recommendation rejection for missing qualification evidence. A versioned, approval-audited qualification import and confirmed inbound ledger are not implemented. Schema and import design should proceed after vocabulary and source-owner decisions are confirmed.
