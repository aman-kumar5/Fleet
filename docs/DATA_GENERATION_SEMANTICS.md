# Data generation semantics

The frozen baseline contains real master identities and synthetic operational records. The generator never writes into the baseline. Historical and V2 datasets retain separate identifiers.

## Production and inventory

Gross requirement equals planned pieces multiplied by the supplied synthetic BOM coefficient. Scrap and rework are configurable prototype allowances. Reservations and issues are recorded separately, and the generator consumes each reservation once. Net consumption equals issued quantity less material returns. Unmet demand is recorded separately without carrying a backorder.

Available equals on-hand less reserved. Inventory position equals on-hand plus confirmed inbound less reserved and backorders. Historical open inbound is unverified, so its position is unavailable. Cover divides available stock by average daily demand over 7, 28 or 56 calendar days. A complete window with zero demand has NO_DEMAND status. Incomplete windows have INSUFFICIENT_DATA status.

The prototype reorder point equals daily demand × (lead time + review period) + safety stock. The policy endpoint requires the caller to supply these unapproved assumptions.

## Procurement and logistics

Master listings establish compatibility evidence only. Qualification remains unknown. The simulator may use listed sources under a labelled prototype policy. Operational recommendations require qualification and human approval.

Original ordered quantity equals original received plus outstanding plus cancelled quantity. Receipt quantity equals accepted plus rejected quantity. Accepted receipts enter stock. Rejected returns never move stock. Accepted returns reduce stock. Linked replacements retain the original PO identity and do not create new demand or procurement. Replacement attempts are bounded by configuration.

See [Simulation methodology](SIMULATION_METHODOLOGY.md) for event keys, assumptions and limitations.
