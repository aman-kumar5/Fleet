# Known limitations

* Operational records and locations are synthetic. Master identities and listed relationships are supplied data. No live GPS, traffic or production feed is connected.
* Supplier qualification is unknown. Procurement cannot recommend a source until approved qualification evidence is available. Scoring uses only available components and unapproved weights.
* Historical inbound is unverified. Inventory position is unavailable when inbound or backorders cannot be confirmed.
* The generator uses synthetic BOM coefficients, configurable allowances and a bounded replacement policy. Unmet demand is not carried as a backorder.
* Statistical forecasts use per-material rolling holdouts. LightGBM, persisted evaluation runs and prediction intervals are not implemented.
* Route optimization covers one lane and one load using estimated distance and historical cost per kilometre. It does not solve multi-stop vehicle routing.
* Scenario results use a single paired seed. Production impact is represented by unmet material, and qualified alternatives and confidence intervals are unavailable.
* The assistant uses a local model to select validated tools. Answers are rendered from deterministic evidence. Simulation requires a separate user action.
* The responsive frontend follows the written design handoff. Figma access or approved screenshots are pending, so visual parity remains unverified.
* The production build has large JavaScript chunks, including the lazy-loaded geographic data. Further splitting and map data optimization remain useful for deployment.
* Potential duplicate master identities require human review. The original archive remains unchanged.
