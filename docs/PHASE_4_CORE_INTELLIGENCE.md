# Phase 4 — Core supply-chain intelligence

## Implemented

### Supplier intelligence

Supplier scores combine delivery reliability, inspection quality, price competitiveness, lead-time consistency and capacity headroom. The default weights are 30%, 25%, 25%, 10% and 10%. The score endpoint accepts alternative weights and normalizes them. Missing components are excluded from the weighted score and reported with evidence coverage.

Price compares the latest recorded order price for the same material across suppliers. Lead consistency uses the coefficient of variation of order-to-arrival duration, with at least three completed shipments. Capacity compares snapshot-month ordered quantity with nominal monthly capacity for materials ordered in that month. Quality uses year-to-date inspection quantities. These are prototype measures and weights require domain approval.

Qualification is material-specific and date-sensitive. The frozen baseline contains no approved qualification history, so listed suppliers remain unknown. A score never grants qualification or permission to order. The qualification resolver supports dated decisions when explicit records are available.

### Materials and inventory

Material views include unit, category, stock, demand, listed sources, qualification availability, dependency and a derived replenishment risk. Cover uses available stock divided by average daily demand. Verified position uses on-hand plus confirmed inbound minus reservations and backorders. Historical inbound remains unverified.

The inventory policy endpoint accepts lead time, review period and safety stock. Missing lead time produces insufficient data. Optional MOQ and lot size produce a rounded suggested quantity when position is verified. Zero demand and unknown position remain explicit states.

### Forecasting

Seasonal naive, level ETS, Croston, SBA and TSB are evaluated using three chronological seven-day holdouts. Each fit uses only the preceding history. Results include MAE, RMSE, WAPE, bias, seasonal-naive comparison and a 91-day forecast. Histories shorter than 28 days return insufficient data. WAPE is null when the actual total is zero.

LightGBM is not enabled. Its feature availability and incremental value against the statistical baseline remain unverified.

### Procurement

The prototype enumerates feasible single-supplier offers, considering explicit qualification, compatibility, MOQ, lots, capacity, price and delivery deadline. It returns selection and rejection reasons and requires approval. An optional target-stock request derives quantity from verified inventory position. No purchase order is created. Missing qualification evidence prevents a recommendation for the frozen baseline.

### Quality

Inspection summaries expose inspected, accepted and rejected quantities, partial rejection counts, monthly trends and supplier-level results. V2 receipt outcomes are returned separately where available. Receipt outcomes do not create inspection records.

## Verification

The Python suite passed 42 tests and 7 subtests, with the separately configured PostgreSQL test skipped in the ordinary run. The live PostgreSQL integration test passed, including supplier scoring and V2 quality availability checks. Playwright passed 67 tests and skipped 5 against the disposable PostgreSQL demo. Live Ollama testing was not enabled. New tests cover scoring, dated qualification, rounding, procurement constraints, forecast baselines and API views.

## Limitations

Supplier comparisons use synthetic historical orders and nominal capacities. Qualification evidence is absent from the supplied dataset. The procurement solver evaluates one supplier at a time and does not optimize split orders. The prototype does not provide approved operational policies, live supplier commitments or purchase execution.
