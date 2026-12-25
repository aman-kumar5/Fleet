# Logistics constraint register

## Verified prototype scope

**Status: Partially implemented.** Current routing compares a single shipment load on an estimated lane against recorded vehicle capacity and availability. The service uses estimated lane distance and historical cost per loaded kilometre. It does not perform multi-stop routing or use live road, traffic or GPS data.

## Existing measurable inputs

| Constraint | Current representation | Limitation |
|---|---|---|
| Shipment/load quantity | Kilograms | No volume or mixed-unit capacity. |
| Vehicle capacity | Recorded kilograms | Dimensions and specialized equipment are not modeled. |
| Lane | Origin and destination IDs | Distance is a simulated estimate. |
| Vehicle availability | Recorded snapshot assignment | No continuously updated dispatch state. |
| Deadline | Caller-supplied days | Business service windows and calendar restrictions are not defined. |
| Cost | Historical cost per loaded kilometre | Not a current carrier quote. |

## Decisions required before multi-stop planning

Logistics owners must specify weight and volume rules, time windows, stop service durations, loading/unloading limits, maximum journey duration, availability timing, cost objective, distance objective and priority rules. They must also define partial loads, shipment splitting, returns and infeasible assignment handling.

## Candidate acceptance tests

Fixtures should verify capacity and quantity conservation, feasible and infeasible assignments, multiple stops, time-window handling, unassigned shipments and rejection explanations. OR-Tools is an option only after constraints and representative lane evidence are approved.
