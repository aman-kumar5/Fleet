# Known limitations

* All operational data is simulated. Only the workbook material and supplier identities and listed relationships are master data.
* Supplier qualification cannot be inferred from a listed mapping. Candidate suppliers are unqualified.
* The generator has a fixed reference period and does not implement all requested scenario controls.
* BOM coefficients are synthetic and cover every product–material combination. Production plans are monthly and actual production is not recorded.
* Demand noise and production factors are correlated, but demand is not calculated from plan × BOM.
* Reservations lack a historical ledger. Receipts do not fully model partials, retries, cancellations or returns.
* Geography and travel distance are assumed. There are no GPS trajectories, live traffic feeds or real-time ETAs.
* Forecasting, optimization, simulation and assistant services have not been implemented or validated.
* Source flag provenance is corrected in a derived copy only. Possible duplicate master IDs require human review.
* The historical low-cover claim of 29 remains unverified.
