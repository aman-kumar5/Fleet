# Simulation methodology

Generator 2.3.0 distributes the supplied synthetic monthly production plan across days and applies the synthetic BOM. Scrap, rework, sourcing, delay and replacement policies are prototype assumptions requiring domain-owner approval.

## Accounting

Gross requirement is planned pieces × kg per piece. Scrap and rework are separate allowances. A reservation is issued once on the same day. Unmet requirements are recorded without carrying a backorder. Opening stock comes from the preceding month-end snapshot. Earlier inbound and reservations are excluded.

Available = on-hand − reserved. Position = on-hand + confirmed inbound − reserved − backorders. Only simulated orders created during the run count as confirmed inbound. Cover uses available stock divided by mean daily demand over the selected calendar window. Zero demand has a NO_DEMAND state. Missing observations produce INSUFFICIENT_DATA.

Original PO quantity equals original receipts plus outstanding plus cancellations. Receipts split into accepted and rejected quantities. Accepted receipts enter stock. A rejected return never enters or leaves stock. An accepted return reduces stock. Replacements link to the preceding shipment, receipt, rejection and return. They retain the original PO identity and do not increase ordered quantity. A configured attempt limit can leave rejection unresolved. Events beyond the run horizon remain pending.

## Paired inputs

SHA-256 derives independent random streams from the seed and stable business keys. Production uses month and product keys. Order and shipment keys use material, order date, split and load index. Quality, cancellation, return and retry draws have separate purposes. Weather uses supplier and dispatch date. Unmatched events have independent draws. Changes to order timing can change keys, so comparisons are paired only for matching events.

Supplier outages defer dispatch, transport events delay arrival, quality events change rejection probability and fuel events change estimated cost. Transport distances and INR/km assumptions are simulated estimates. Single-seed comparisons do not provide confidence intervals.

Run a new immutable output directory with

```text
python -m supplychainiq.generation.run --output data/generated/my_run --seed 42 --scenario BASELINE
python -m scripts.verify_generation --report reports/generation_reconciliation/v2_3_seed42.json
```

The manifest records configuration, source and generator hashes, output hashes, seed, run ID and reconciliation checks. Existing 2.2.1 runs remain unchanged and lack the new replacement links.

## Isolated scenario API

POST to `/api/v1/simulations` with a scenario and optional seed, supplier ID, duration and other supported inputs. Results are stored only in the simulation schema. The comparison reports shortage, closing stock and estimated costs. Unmet kilograms are a production-impact indicator and do not establish lost production. Qualified alternatives and uncertainty intervals remain unavailable.
