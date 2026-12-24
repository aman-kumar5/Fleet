# Existing architecture

The original generator reads the workbook and writes CSVs under its own data directory. It connects simulated purchases, shipments, receipts, inventory and trips, while demand uses category factors and noise. The original validator checks selected relationships and accounting.

The workspace adds a read-only baseline audit, separate operational and offline-evaluation loaders, derived provenance overlays, inventory calculations and tests. The Figma file is a desktop design reference. There is no existing server or browser application to migrate.

The original generator writes into its own data tree. Do not run it against the preserved baseline. For historical regeneration, use a separate copy of the archive.
