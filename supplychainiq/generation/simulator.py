"""Connected, deterministic prototype simulation. All quantities are kilograms."""
from collections import defaultdict
from datetime import timedelta
from math import ceil
import numpy as np
import pandas as pd
from .config import GenerationConfig
from .production import production_requirements
from .random_inputs import event_rng


def simulate(config: GenerationConfig, plan: pd.DataFrame, bom: pd.DataFrame,
             terms: pd.DataFrame, opening: dict[int, float], vehicles: pd.DataFrame,
             routes: pd.DataFrame) -> dict[str, pd.DataFrame]:
    config.validate()
    daily, requirements, detail = production_requirements(plan, bom, config)
    start, end = pd.Timestamp(config.start), pd.Timestamp(config.end)
    days = pd.date_range(start, end)
    if set(days.to_period("M")) - set(pd.to_datetime(plan.month).dt.to_period("M")):
        raise ValueError("Production plan must cover every requested month")
    if requirements.empty:
        raise ValueError("No production requirements in requested period")
    materials = sorted(int(m) for m in requirements.material_id.unique())
    if set(materials) - set(opening):
        raise ValueError("Opening balance required for every material")
    if vehicles.empty or (vehicles.capacity_kg <= 0).any():
        raise ValueError("Positive vehicle capacity required")
    if (terms[["moq_kg", "lot_size_kg", "monthly_capacity_kg", "lead_time_days"]] <= 0).any().any():
        raise ValueError("Positive commercial constraints required")
    if terms.duplicated(["material_id", "supplier_id"]).any():
        raise ValueError("Duplicate commercial terms")
    # Only listed relationships are supplied by the caller. No candidate pool is loaded.
    sourcing = {}
    for m, group in terms.groupby("material_id"):
        sourcing[int(m)] = group.sort_values(["lead_time_days", "unit_price_inr", "supplier_id"]).iloc[0]
    if set(materials) - set(sourcing):
        raise ValueError("Missing listed sourcing terms")
    distance = routes.set_index("supplier_id").est_road_km.to_dict()
    if any(int(t.supplier_id) not in distance for t in sourcing.values()):
        raise ValueError("Estimated distance required for selected suppliers")
    selected_supplier = (config.supplier_id if config.supplier_id is not None else
                         int(terms.groupby("supplier_id").size().sort_values(ascending=False).index[0]))
    if selected_supplier not in set(terms.supplier_id):
        raise ValueError("Scenario supplier must be a listed source")
    outage = config.scenario in {"SUPPLIER_DISRUPTION", "COMBINED_DISRUPTION"}
    transport = config.scenario in {"TRANSPORT_DISRUPTION", "COMBINED_DISRUPTION"}
    quality = config.scenario in {"QUALITY_ISSUE", "COMBINED_DISRUPTION"}
    fuel = config.scenario in {"FUEL_COST_INCREASE", "COMBINED_DISRUPTION"}
    event_start = start + timedelta(days=7)
    event_end = event_start + timedelta(days=config.disruption_days)
    needs = requirements.pivot(index="date", columns="material_id", values="required_kg").reindex(
        index=[d.date().isoformat() for d in days], columns=materials).fillna(0).to_numpy()
    order_needs = {(day,int(m)):list(zip(group.production_order_id,group.required_kg))
                   for (day,m),group in detail.groupby(["date","material_id"],sort=True)}
    stock = {m: float(opening[m]) for m in materials}
    if any(not np.isfinite(v) or v < 0 for v in stock.values()):
        raise ValueError("Opening balances must be finite and nonnegative")
    inbound = defaultdict(float)
    capacity_used = defaultdict(float)
    fleet = [{"id": str(v.vehicle_id), "capacity": float(v.capacity_kg), "free": start}
             for v in vehicles.sort_values("vehicle_id").itertuples()]
    max_load = max(v["capacity"] for v in fleet)
    orders, shipments, receipts, returns, events, trips, allocations, tx, snapshots, consumption = ([] for _ in range(10))
    dispatch_queue, arrival_queue, return_queue = defaultdict(list), defaultdict(list), defaultdict(list)
    rejection_queue = defaultdict(list)
    rejection_events = []
    shipment_by_id = {}
    order_by_id = {}

    def event(sid, day, kind, qty):
        events.append({"shipment_id": sid, "date": day.date().isoformat(), "event_type": kind, "qty_kg": qty})

    def transaction(m, day, kind, qty, ref):
        tx.append({"transaction_id": f"TX{len(tx)+1:07d}", "date": day.date().isoformat(),
                   "material_id": m, "type": kind, "qty_kg": qty, "balance_kg": stock[m], "reference_id": ref})

    def draw(key, *purpose):
        return event_rng(config.seed, key, *purpose)

    def create_shipment(order, qty, dispatch_day, day, lead, key, attempt=0,
                        parent=None, receipt=None, rejection=None, returned=None):
        shipment_id = f"V2SHP{len(shipments)+1:06d}"
        shipment = {"shipment_id": shipment_id, "po_id": order["po_id"],
                    "material_id": order["material_id"], "qty_kg": qty,
                    "planned_dispatch": dispatch_day.date().isoformat(), "dispatch_date": None,
                    "arrival_date": None, "status": "PLANNED", "supplier_id": order["supplier_id"],
                    "lead_days": lead, "delivery_attempts": 0,
                    "shipment_kind": "REPLACEMENT" if attempt else "ORIGINAL",
                    "replacement_attempt": attempt, "replaces_shipment_id": parent,
                    "replaces_receipt_id": receipt, "rejection_id": rejection,
                    "return_id": returned, "random_key": key}
        shipments.append(shipment)
        shipment_by_id[shipment_id] = shipment
        dispatch_queue[dispatch_day].append(shipment_id)
        event(shipment_id, day, "CREATED", qty)

    for m in materials:
        transaction(m, start, "OPENING", stock[m], "")

    def place_order(m, day, qty, term):
        sid = int(term.supplier_id)
        key = (sid, day.year, day.month)
        # Capacity is shared across materials at supplier level. Pair terms are the available proxy.
        room = max(0, float(term.monthly_capacity_kg) - capacity_used[key])
        lot = float(term.lot_size_kg)
        quantity = min(ceil(max(qty, float(term.moq_kg)) / lot) * lot, int(room // lot) * lot)
        if quantity < float(term.moq_kg):
            return
        capacity_used[key] += quantity
        oid = f"V2PO{len(orders)+1:06d}"
        key = f"{m}:{day.date().isoformat()}"
        cancel_rng = draw(key, "cancellation")
        cancelled = (quantity * float(cancel_rng.choice([.25, 1.0]))
                     if cancel_rng.random() < config.cancellation_probability else 0.0)
        order = {"po_id": oid, "material_id": m, "supplier_id": sid, "order_date": day.date().isoformat(),
                 "ordered_kg": quantity, "cancelled_kg": cancelled, "received_kg": 0.0,
                 "outstanding_kg": quantity-cancelled, "unit_price_inr": float(term.unit_price_inr),
                 "accepted_kg": 0.0, "replacement_dispatched_kg": 0.0,
                 "source_policy": "SIMULATION_LISTED_UNVERIFIED"}
        if config.scenario == "ALTERNATIVE_SUPPLIER" and sid != int(sourcing[m].supplier_id):
            order["source_policy"] = "SIMULATION_ALTERNATIVE_UNVERIFIED"
        orders.append(order)
        order_by_id[oid] = order
        inbound[m] += quantity-cancelled
        lead = int(term.lead_time_days)
        if config.scenario == "LEAD_TIME_INCREASE" and event_start <= day < event_end:
            lead += config.extra_transit_days
        dispatch = day + timedelta(days=max(1, lead//3))
        remaining = quantity-cancelled
        lots = ([remaining*.6, remaining*.4] if draw(key, "split").random() < config.partial_probability else [remaining])
        for wave, lot_qty in enumerate(lots):
            load_index = 0
            while lot_qty > 1e-7:
                load = min(max_load, lot_qty)
                lot_qty -= load
                dispatch_day = dispatch + timedelta(days=wave*2)
                create_shipment(order, load, dispatch_day, day, lead, f"{key}:{wave}:{load_index}")
                load_index += 1

    for i, day in enumerate(days):
        # Rejected goods never enter stock. A return authorization can trigger
        # a separately linked replacement without creating a new PO.
        for rejection in rejection_queue.pop(day, []):
            original = shipment_by_id[rejection["shipment_id"]]
            ret = {"return_id": f"RET{len(returns)+1:06d}", "receipt_id": rejection["receipt_id"],
                   "material_id": original["material_id"], "date": day.date().isoformat(),
                   "qty_kg": rejection["qty_kg"], "return_kind": "REJECTED",
                   "rejection_id": rejection["rejection_id"]}
            returns.append(ret)
            event(original["shipment_id"], day, "REJECTED_RETURN", ret["qty_kg"])
            attempt = original["replacement_attempt"] + 1
            if attempt <= config.max_replacement_attempts:
                order = order_by_id[original["po_id"]]
                qty = ret["qty_kg"]
                inbound[original["material_id"]] += qty
                order["replacement_dispatched_kg"] += qty
                create_shipment(order, qty, day, day, original["lead_days"],
                                original["random_key"] + ":R", attempt, original["shipment_id"],
                                rejection["receipt_id"], rejection["rejection_id"], ret["return_id"])
        for rid in return_queue.pop(day, []):
            receipt = rid
            m = receipt["material_id"]
            qty = min(stock[m], receipt["proposed_return_kg"])
            if qty > 0:
                stock[m] -= qty
                ret = {"return_id": f"RET{len(returns)+1:06d}", "receipt_id": receipt["receipt_id"],
                       "material_id": m, "date": day.date().isoformat(), "qty_kg": qty,
                       "return_kind": "ACCEPTED", "rejection_id": None}
                returns.append(ret)
                transaction(m, day, "SUPPLIER_RETURN", -qty, ret["return_id"])
        for sid in arrival_queue.pop(day, []):
            sh = shipment_by_id[sid]
            m, qty = sh["material_id"], sh["qty_kg"]
            sh["delivery_attempts"] += 1
            if sh["delivery_attempts"] == 1 and draw(sh["random_key"], "delivery_retry").random() < config.delivery_retry_probability:
                sh["status"] = "RETRY_PENDING"
                arrival_queue[day+timedelta(days=config.retry_delay_days)].append(sid)
                event(sid, day, "DELIVERY_ATTEMPT_FAILED", qty)
                continue
            rate = min(1, config.rejection_rate * (4 if quality and event_start <= day < event_end else 1))
            quality_rng = draw(sh["random_key"], "quality")
            rejected = qty * float(quality_rng.uniform(.15, 1)) if quality_rng.random() < rate else 0.0
            accepted = qty-rejected
            receipt = {"receipt_id": f"V2GR{len(receipts)+1:06d}", "shipment_id": sid, "po_id": sh["po_id"],
                       "material_id": m, "date": day.date().isoformat(), "received_kg": qty,
                       "accepted_kg": accepted, "rejected_kg": rejected, "proposed_return_kg": 0.0,
                       "receipt_kind": sh["shipment_kind"]}
            receipts.append(receipt)
            stock[m] += accepted
            inbound[m] -= qty
            order = order_by_id[sh["po_id"]]
            if sh["shipment_kind"] == "ORIGINAL":
                order["received_kg"] += qty
                order["outstanding_kg"] -= qty
            order["accepted_kg"] += accepted
            sh["status"] = "DELIVERED"
            sh["arrival_date"] = day.date().isoformat()
            event(sid, day, "ARRIVED", qty)
            transaction(m, day, "RECEIPT", accepted, receipt["receipt_id"])
            if rejected > 0:
                rejection = {"rejection_id": f"REJ{len(rejection_events)+1:06d}",
                             "shipment_id": sid, "receipt_id": receipt["receipt_id"],
                             "po_id": sh["po_id"], "qty_kg": rejected, "date": day.date().isoformat()}
                rejection_events.append(rejection)
                event(sid, day, "REJECTED", rejected)
                rejection_queue[day+timedelta(days=config.replacement_delay_days)].append(rejection)
            return_rng = draw(sh["random_key"], "accepted_return")
            if return_rng.random() < config.return_probability and accepted > 0:
                receipt["proposed_return_kg"] = accepted * float(return_rng.uniform(.01, .1))
                return_queue[day+timedelta(days=2)].append(receipt)

        # A shipment waits in the queue when all feasible vehicles are occupied.
        for sid in dispatch_queue.pop(day, []):
            sh = shipment_by_id[sid]
            if outage and sh["supplier_id"] == selected_supplier and event_start <= day < event_end:
                dispatch_queue[event_end].append(sid)
                event(sid, day, "SUPPLIER_DELAY", sh["qty_kg"])
                continue
            active_fleet = fleet
            if config.scenario == "CAPACITY_REDUCTION" and event_start <= day < event_end:
                unavailable = ceil(len(fleet) * config.capacity_reduction)
                active_fleet = fleet[unavailable:]
            free = [v for v in active_fleet if v["free"] <= day and v["capacity"] >= sh["qty_kg"]]
            if not free:
                if len(active_fleet) < len(fleet):
                    event(sid, day, "CAPACITY_WAIT", sh["qty_kg"])
                dispatch_queue[day+timedelta(days=1)].append(sid)
                continue
            vehicle = min(free, key=lambda v: (v["capacity"], v["id"]))
            km = float(distance[sh["supplier_id"]])
            if not np.isfinite(km) or km < 0:
                raise ValueError("Invalid estimated distance")
            weather_rng = draw(str(sh["supplier_id"]), day.date().isoformat(), "weather")
            rain = float(weather_rng.gamma(.8, 18)) if day.month in (6, 7, 8, 9) else float(weather_rng.gamma(.5, 2))
            traffic = float(weather_rng.lognormal(0, .08) * (1 + rain*.004))
            drive = max(1, ceil(km / 350 * traffic))
            delayed = transport or (config.scenario == "SHIPMENT_DELAY" and sh["supplier_id"] == selected_supplier)
            delay = config.extra_transit_days if delayed and event_start <= day < event_end else 0
            if delay:
                event(sid, day, "SIMULATED_TRANSIT_DELAY", sh["qty_kg"])
            arrival = day + timedelta(days=max(drive, sh["lead_days"] - sh["lead_days"]//3) + delay)
            vehicle["free"] = arrival + timedelta(days=drive)
            sh["dispatch_date"], sh["status"] = day.date().isoformat(), "IN_TRANSIT"
            arrival_queue[arrival].append(sid)
            trips.append({"trip_id": f"V2TR{len(trips)+1:06d}", "shipment_id": sid, "vehicle_id": vehicle["id"],
                          "dispatch_date": day.date().isoformat(), "available_date": vehicle["free"].date().isoformat(),
                          "load_kg": sh["qty_kg"], "capacity_kg": vehicle["capacity"], "estimated_km": km,
                          "simulated_rain_mm": rain, "simulated_traffic_index": traffic,
                          "estimated_cost_inr": km*12*(1.25 if fuel else 1)})
            event(sid, day, "DISPATCHED", sh["qty_kg"])

        for j, m in enumerate(materials):
            required = float(needs[i, j])
            allocated = 0.0
            for production_id, need in order_needs.get((day.date().isoformat(),m), []):
                issue = min(stock[m], float(need))
                if issue <= 0:
                    continue
                rid = f"RES{len(allocations)+1:07d}"
                allocations.append({"reservation_id": rid, "production_order_id":production_id,
                                    "material_id": m, "reserved_date": day.date().isoformat(),
                                    "release_date": day.date().isoformat(), "reserved_kg": issue,
                                    "issued_kg": issue, "status": "CONSUMED"})
                stock[m] -= issue
                allocated += issue
                transaction(m, day, "ISSUE", -issue, rid)
            consumption.append({"date": day.date().isoformat(), "material_id": m, "required_kg": required,
                                "allocated_kg": allocated, "issued_kg": allocated, "returned_kg": 0.0,
                                "net_consumption_kg": allocated, "unmet_kg": required-allocated})
            # Planned demand is available at order time. No future actuals are used.
            future = needs[i+1:min(len(days), i+1+config.target_days), j]
            review = needs[i+1:min(len(days), i+1+config.review_days), j]
            term = sourcing[m]
            if (config.scenario == "ALTERNATIVE_SUPPLIER" and int(term.supplier_id) == selected_supplier
                    and event_start <= day < event_end):
                alternatives = terms[(terms.material_id == m) & (terms.supplier_id != selected_supplier)
                                     & terms.supplier_id.isin(distance)]
                if not alternatives.empty:
                    term = alternatives.sort_values(["lead_time_days", "unit_price_inr", "supplier_id"]).iloc[0]
            position = stock[m] + inbound[m]
            if position < float(review.sum()) and future.sum() > position:
                place_order(m, day, float(future.sum()-position), term)
            snapshots.append({"date": day.date().isoformat(), "material_id": m,
                              "on_hand_kg": stock[m], "reserved_kg": 0.0, "confirmed_inbound_kg": inbound[m],
                              "backorders_kg": 0.0})
    for order in orders:
        order["status"] = ("OPEN" if order["outstanding_kg"] > 1e-6 else
                           "CANCELLED" if order["received_kg"] < 1e-6 else "CLOSED")
    tables = {"production_daily": daily, "requirement_detail":detail,
            "bom_coefficients":bom[["product_id","material_id","kg_per_piece"]].copy(),
            "requirements": requirements, "purchase_orders": pd.DataFrame(orders),
            "shipments": pd.DataFrame(shipments), "receipts": pd.DataFrame(receipts),
            "returns": pd.DataFrame(returns), "shipment_events": pd.DataFrame(events),
            "rejection_events": pd.DataFrame(rejection_events),
            "vehicle_trips": pd.DataFrame(trips), "reservations": pd.DataFrame(allocations),
            "inventory_transactions": pd.DataFrame(tx), "inventory_snapshots": pd.DataFrame(snapshots),
            "consumption": pd.DataFrame(consumption)}
    empty_columns = {
        "purchase_orders":["po_id","material_id","supplier_id","order_date","ordered_kg","cancelled_kg",
                           "received_kg","outstanding_kg","unit_price_inr","source_policy","status"],
        "shipments":["shipment_id","po_id","material_id","qty_kg","planned_dispatch","dispatch_date",
                     "arrival_date","status","supplier_id","lead_days","delivery_attempts"],
        "receipts":["receipt_id","shipment_id","po_id","material_id","date","received_kg","accepted_kg",
                    "rejected_kg","proposed_return_kg"],
        "returns":["return_id","receipt_id","material_id","date","qty_kg"],
        "shipment_events":["shipment_id","date","event_type","qty_kg"],
        "vehicle_trips":["trip_id","shipment_id","vehicle_id","dispatch_date","available_date","load_kg",
                         "capacity_kg","estimated_km","simulated_rain_mm","simulated_traffic_index","estimated_cost_inr"],
        "reservations":["reservation_id","production_order_id","material_id","reserved_date","release_date",
                        "reserved_kg","issued_kg","status"],
    }
    for name, columns in empty_columns.items():
        if tables[name].empty:
            tables[name] = pd.DataFrame(columns=columns)
    if tables["rejection_events"].empty:
        tables["rejection_events"] = pd.DataFrame(columns=["rejection_id", "shipment_id", "receipt_id", "po_id", "qty_kg", "date"])
    return tables
