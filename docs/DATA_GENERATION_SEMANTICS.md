# Data generation semantics

All V2 values are prototype assumptions. A domain owner must review BOM coefficients, scrap, rework, allocation, reservation timing, partial delivery and return policy before any operational use.

## Production

Distribute monthly plan quantities across calendar days using seeded variation. Multiply planned pieces by the supplied synthetic BOM coefficients. Add configurable scrap and rework allowances. Gross requirements, reserved allocation, issued material, returned material, net consumption and unmet requirement are distinct values. An allocation reserves stock once and an issue consumes that reservation once.

## Inventory

Available = on-hand − reserved. Position = on-hand + confirmed inbound − reserved − backorders. Cover = available / calendar-day mean demand. Zero demand has a NO_DEMAND state. Historical snapshots cannot reconstruct past reservations. V2 starts from a labelled opening balance and an explicit reservation ledger.

Reorder point = daily demand × (lead time + review period) + safety stock. The variance formula and service factor are configurable assumptions. Missing inputs produce an unavailable result.

## Procurement and logistics

Master listings do not establish qualification. V2 may simulate purchases from listed relationships using an explicitly labelled simulation policy. Unqualified candidates are excluded. A real recommendation requires recorded qualification.

PO ordered quantity = received quantity + outstanding quantity + cancelled quantity. Receipt quantity = accepted + rejected. Returns are separate movements and do not erase receipt history. Replacement quantities require a linked event. Simulated transport distances and delays are estimates.

## Versions

Keep the historical baseline unchanged. Each generated run records its seed, configuration, source hashes, version, timestamp, transformations, validation and reconciliation. Scenario runs are isolated and use comparable seeds.
