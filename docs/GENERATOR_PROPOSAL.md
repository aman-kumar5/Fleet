# Proposed generator changes

Keep the original archive and historical output immutable. Write versioned runs with a seed, configuration, source hashes and transformation log.

1. Load immutable master IDs and separately labelled inferred attributes. Keep candidates out of operational sourcing.
2. Generate daily product plans from monthly plans. Apply product-specific BOM coefficients, scrap and rework assumptions approved by a domain owner.
3. Compute gross demand from plan × BOM. Subtract explicitly allocated material once. Track issued and unmet demand separately.
4. Maintain reservation and inventory ledgers. Use accepted receipts to replenish stock. Record outstanding and cancelled PO quantities explicitly.
5. Generate dispatches and receipts as events, including partials, returns and retries. Reconcile each quantity by line and shipment.
6. Assign feasible vehicles using estimated distances and daily simulated traffic and weather. Preserve unassigned quantities.
7. Apply scenario events through shared state so disruption affects lead time, receipts, shortages and fulfillment.
8. Export immutable versioned datasets and reconciliation reports. Use common seeds for scenario comparisons.

Approval is needed for BOM coefficients, scrap, rework, allocation policy, reservation timing and partial-delivery semantics. Historical mode remains available for comparison.
