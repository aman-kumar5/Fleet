# Phase 5 — Logistics, disruptions and Digital Twin

## Logistics

Fleet views provide recorded vehicle classes, capacity, trip counts, utilization, empty capacity and snapshot availability. Arrival performance uses linked shipments with both planned and actual arrival dates. The fleet summary is available at `GET /api/v1/fleet/summary`. V2 runs without vehicle master records expose only vehicles observed in trips.

Shipment detail includes a tracking summary, chronological events, receipt quantities, linked returns and replacement shipments where the source provides them. Missing dates and unavailable links remain unknown. All tracking is based on synthetic records.

Route optimization enumerates feasible single-load assignments using recorded vehicle capacity and availability and historical cost per loaded kilometre. The request accepts a deadline, traffic multiplier and weather delay. Results include the most recent recorded lane assignment where available, feasible alternatives, constraint violations and travel assumptions. Distances and costs are estimates.

## Disruptions

The monitoring feed combines recorded synthetic events with derived low-cover, shortage, single-listed-source, lead-time and shipment-delay alerts. Each alert includes an explanation and evidence references. Single-listed-source alerts do not establish supplier qualification.

## Digital Twin

The scenario form supports supplier outages, demand growth, lead-time increases, shipment delays, quality rejection, fleet capacity reduction, alternative listed suppliers, transport delays and fuel cost increases. The default event starts seven days into the run and lasts the configured number of days. Supplier-specific scenarios accept an optional supplier ID.

The baseline and scenario use the same seed and stable event-keyed random streams. Matching events share draws. Changed order timing can create unmatched events. Scenario results are persisted in the simulation schema only. The inventory ledger is never updated by a simulation.

Results include affected materials, weekly closing-stock series, unmet quantities, a proportional production-at-risk proxy, estimated shipment delay and cost differences. Alternative sources are listed, unverified candidates. No orders are placed.

## Verification

The Python suite passed 45 tests and 11 subtests, with the PostgreSQL test skipped in the ordinary run. The frontend production build passed. Full-size baseline, repeated baseline and combined scenario generation each passed 35 reconciliation checks. Baseline output hashes matched. See [generation report](../reports/generation_reconciliation/v2_4_seed42.json).

The live PostgreSQL integration test passed, including scenario persistence and inventory isolation. The initial approval attempt hit a usage limit, and a later approved run succeeded. Playwright passed 67 tests and skipped 5 across desktop, tablet and mobile. Live Ollama testing was not enabled.

## Limitations

The route solver handles a single lane and load. Simulation uses a deterministic daily event queue. Capacity reduction removes a fraction of vehicles by count. Alternative activation selects the fastest listed alternative when one exists. Qualification, live traffic, weather and GPS feeds are unavailable. Single-seed results have no confidence interval.
