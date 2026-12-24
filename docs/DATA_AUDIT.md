# Baseline audit

## Scope

The supplied archive was extracted to `baseline/` after validating entry paths, duplicate names and total size. The archive and extracted files remain unchanged. SHA-256 hashes are in `reports/baseline_hashes.json`. The snapshot date is 23 December 2026.

The audit reads all 32 CSVs, the manifest, source workbook, generator, validation script and project blueprint. The original validator passes all 20 checks. The extended audit passes 92 structural, referential and accounting checks. These checks do not establish that the simulated business process is realistic.

## Findings

* The master contains 112 materials, 49 suppliers and 121 listed pairs. 103 materials have one listed supplier and nine have two. Listing does not establish qualification or exclusivity.
* Consumption uses category-level demand factors and noise rather than the sum of product plan quantities times BOM coefficients. The monthly comparison is in `reports/bom_monthly_comparison.csv`. It excludes the incomplete snapshot month and future plans.
* The reported 29 low-cover materials cannot be reproduced from the supplied snapshot using the tested methods. The 28-calendar-day demand method yields 27 using on-hand stock and 35 using available stock. Averaging only recorded demand rows yields 42 using on-hand stock. See `reports/cover_comparison.csv` for 7, 28 and 56-day variants.
* Review flags are derived analysis and are incorrectly marked REAL_MASTER in the original CSV. Original identifiers remain unchanged.
* Candidates are separate and NOT_QUALIFIED. The source does not include all requested qualification metadata.
* Supplier locations, road distances, weather and trips are simulated. There are no GPS trajectories or actual road-network routes.
* Reservations exist only in the current snapshot. Historical availability cannot be reconstructed from a reservation ledger.
* The simulator models one shipment per dispatched PO line and one receipt per delivered shipment. It does not represent the requested partial deliveries, retries, returns and cancellations comprehensively.

## Reproduce

From the workspace root run `python audit_tools/audit_dataset.py`. It writes reports and the data dictionary outside the baseline. Extraction is a one-time operation using `python audit_tools/extract_baseline.py` and refuses to overwrite an existing baseline.

## Decision required

Approve the proposed production-driven demand and reservation semantics in the issue register before changing the simulator's business behavior. The baseline remains available for comparison.
