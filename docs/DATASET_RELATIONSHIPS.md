# Dataset relationships

The machine-readable reference checks are in `reports/relationship_validation.csv`.

* Materials and suppliers connect through material_suppliers. Supplier terms and prices use the same material–supplier pair.
* Products connect to bill_of_materials and production_plan. The generator does not enforce a direct monthly reconciliation between plan × BOM and demand.
* Purchase orders have lines. Lines reference the listed material–supplier pair. Shipments reference lines, receipts reference shipments and lines, and inspections reference receipts.
* Inventory transactions reference materials. Receipt transactions reference goods receipts. Issue transactions currently lack a consumption reference.
* Vehicle trips reference vehicles and locations. Trip shipments allocate quantities to shipments. Shipment events reference shipments.
* Inventory snapshots and consumption are material-by-date records. Supplier performance is aggregated from receipts.
* Simulation candidates reference materials in a separate namespace. They must not enter procurement.
* Ground-truth parameters are restricted to offline evaluation and are not an operational relationship.

The existing model is largely one-to-one for line, shipment and receipt. Supporting split deliveries requires explicit one-to-many quantities and status rules.
