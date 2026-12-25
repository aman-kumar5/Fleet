# Known limitations

* Operational records and locations are synthetic. Master identities and listed relationships are supplied data. No live GPS, traffic or production feed is connected.
* Supplier qualification is unknown. Procurement cannot recommend a source until approved qualification evidence is available. Scoring uses only available components and unapproved weights.
* Historical inbound is unverified. Inventory position is unavailable when inbound or backorders cannot be confirmed.
* The generator uses synthetic BOM coefficients, configurable allowances and a bounded replacement policy. Unmet demand is not carried as a backorder.
* Statistical forecasts use per-material rolling holdouts. LightGBM, persisted evaluation runs and prediction intervals are not implemented.
* Route optimization covers one lane and one load using estimated distance and historical cost per kilometre. It does not solve multi-stop vehicle routing.
* Scenario results use a single paired seed. Production impact is represented by unmet material, and qualified alternatives and confidence intervals are unavailable.
* The assistant uses a local model to select validated tools. Answers are rendered from deterministic evidence. Simulation requires a separate user action.
* Phase 6.1 reviewed supplied Figma overview screenshots. Full-resolution frames, mobile designs and interaction-state approval remain pending.
* Page and chart loading were split in Phase 6.1 and map geometry was reduced. The build no longer reports large chunks. Real-device loading performance remains unbenchmarked.
* Potential duplicate master identities require human review. The original archive remains unchanged.
