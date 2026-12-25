# Digital Twin and scenario evaluation report

## Current implementation

**Status: Partially implemented.** Scenarios use isolated result records and paired stable-key random streams. Baseline and scenario runs share matching exogenous draws. Simulation does not update operational inventory. User actions explicitly submit the scenario and assumptions.

## Verification

Generator and scenario reconciliation tests cover baseline accounting, linked returns/replacements and isolated execution. PostgreSQL integration passed, including scenario persistence. The Playwright comparison flow passed across desktop, tablet and mobile. These tests verify the current prototype behavior, not production impact.

## Interpretation limits

Unmet kilograms are a material requirement proxy. They are not confirmed production impact. One paired seed does not measure variability or establish a confidence interval. Qualified alternatives are unavailable without approved qualification evidence. Transport and cost values remain estimated or simulated.

## Next steps

Add configurable paired replications with shared random inputs and distinct scenario state. Store each seed and run ID. Report means, medians, dispersion and selected percentiles where the replication method supports them. Keep shortage, unmet requirement, estimated impact and confirmed impact separate. Add tests for repeated runs, no feasible alternative, insufficient evidence and unchanged inventory.
