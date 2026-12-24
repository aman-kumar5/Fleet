# Simulation methodology

The V2 generator is a seeded, daily prototype. It distributes synthetic monthly production plans across days and applies synthetic BOM coefficients, scrap and rework allowances. Stock-constrained allocations are immediately issued. Unmet demand is recorded separately without a carried backorder.

Daily production orders link to material requirements and reservation records. See [V2 data dictionary](DATA_V2_DICTIONARY.md).

Orders are simulated from listed, unverified relationships. The selected source minimizes lead time then price. Lot sizes, MOQ and monthly capacity constrain ordering. No candidate supplier enters this workflow.

The starting on-hand balance comes from the preceding month-end snapshot. Earlier inbound and reservations are deliberately excluded from this isolated run. New simulated orders are treated as confirmed inbound. Reservations are created and consumed on the same day.

Shipments can split, wait for vehicles, fail an initial delivery attempt, be partially rejected or be returned. Cancellations reduce outstanding quantities. Returns are separate stock movements. Automatic replacement orders are not linked to the original receipt.

Travel uses estimated distance, simulated weather and traffic, and a prototype INR/km cost. Supplier outages defer dispatch, transport events delay arrival, quality events increase rejection probability and fuel events increase estimated cost. Identical seeds reproduce a run. Random draws can diverge between scenarios, so results are not yet paired by common random numbers.

All rates and policies are configurable prototype assumptions. No output represents actual KOHLER performance or guaranteed savings.

Run `python -m supplychainiq.generation.run --output data/generated/my_new_run --seed 42 --scenario BASELINE`. Supply `--config path.json` to override prototype parameters. The start must follow an available month-end snapshot.
