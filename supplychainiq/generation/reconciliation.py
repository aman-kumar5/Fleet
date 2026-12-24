"""Reconcile generated quantities and event relationships."""
import numpy as np
import pandas as pd


def reconcile(tables: dict[str, pd.DataFrame], tolerance: float = .001) -> list[dict]:
    checks = []

    def check(name, bad):
        count = int(bad.sum()) if hasattr(bad, "sum") else int(bad)
        checks.append({"check": name, "status": "PASS" if count == 0 else "FAIL", "failed_count": count})

    req = tables["requirements"]
    expanded = tables["production_daily"].merge(tables["bom_coefficients"], on="product_id")
    expanded["expected_kg"] = expanded.planned_pieces * expanded.kg_per_piece
    expected = expanded.groupby(["date","material_id"]).expected_kg.sum()
    actual = req.set_index(["date","material_id"]).gross_kg
    check("Gross requirement = daily plan × BOM", (expected-actual).abs() > tolerance)
    check("Gross + scrap + rework = requirement",
          (req.gross_kg + req.scrap_kg + req.rework_kg - req.required_kg).abs() > tolerance)
    con = tables["consumption"]
    check("Requirement = issued + unmet", (con.required_kg - con.issued_kg - con.unmet_kg).abs() > tolerance)
    reservations = tables["reservations"]
    if not reservations.empty:
        check("Reservations reference production orders",
              ~reservations.production_order_id.isin(tables["production_daily"].production_order_id))
        check("Issued quantity <= reserved", reservations.issued_kg > reservations.reserved_kg + tolerance)
        allocated = reservations.groupby(["reserved_date","material_id"]).issued_kg.sum()
        expected_issued = con.set_index(["date","material_id"]).issued_kg
        check("Reserved issues equal consumption",
              (allocated.reindex(expected_issued.index,fill_value=0)-expected_issued).abs() > tolerance)
    check("Net consumption = issued - returned",
          (con.net_consumption_kg - con.issued_kg + con.returned_kg).abs() > tolerance)
    check("Nonnegative unmet", con.unmet_kg < -tolerance)
    check("Nonnegative stock", tables["inventory_snapshots"].on_hand_kg < -tolerance)
    orders = tables["purchase_orders"]
    shipments = tables["shipments"]
    linked_replacements = "shipment_kind" in shipments
    if not orders.empty:
        check("Ordered = received + outstanding + cancelled",
              (orders.ordered_kg - orders.received_kg - orders.outstanding_kg - orders.cancelled_kg).abs() > tolerance)
        originals = shipments[shipments.shipment_kind.eq("ORIGINAL")] if linked_replacements else shipments
        shipped = (originals.groupby("po_id").qty_kg.sum().reindex(orders.po_id, fill_value=0).to_numpy()
                   if not originals.empty else np.zeros(len(orders)))
        check("Shipment allocation = ordered less cancelled",
              np.abs(shipped - (orders.ordered_kg-orders.cancelled_kg).to_numpy()) > tolerance)
    receipts = tables["receipts"]
    if not receipts.empty:
        check("Receipt IDs unique", receipts.receipt_id.duplicated())
        check("One receipt per shipment", receipts.shipment_id.duplicated())
        check("Receipt = accepted + rejected",
              (receipts.received_kg-receipts.accepted_kg-receipts.rejected_kg).abs() > tolerance)
        check("Receipt references shipment", ~receipts.shipment_id.isin(tables["shipments"].shipment_id))
        linked = receipts.merge(tables["shipments"][["shipment_id","arrival_date","qty_kg"]],on="shipment_id")
        check("Receipt matches shipment arrival", linked.date != linked.arrival_date)
        check("Receipt quantity <= shipment", linked.received_kg > linked.qty_kg + tolerance)
        if linked_replacements:
            accepted = receipts.groupby("po_id").accepted_kg.sum().reindex(orders.po_id, fill_value=0).to_numpy()
            check("PO accepted equals all accepted receipts", np.abs(accepted-orders.accepted_kg.to_numpy()) > tolerance)
        check("Receipt does not precede dispatch",
              pd.to_datetime(receipts.merge(tables["shipments"][["shipment_id","dispatch_date"]], on="shipment_id").date) <
              pd.to_datetime(receipts.merge(tables["shipments"][["shipment_id","dispatch_date"]], on="shipment_id").dispatch_date))
    returns = tables["returns"]
    if not returns.empty:
        check("Returns reference receipts", ~returns.receipt_id.isin(receipts.receipt_id))
        accepted_returns = returns[returns.return_kind.eq("ACCEPTED")] if "return_kind" in returns else returns
        returned = accepted_returns.groupby("receipt_id").qty_kg.sum()
        accepted = receipts.set_index("receipt_id").accepted_kg.reindex(returned.index)
        check("Returns <= accepted receipt", returned > accepted + tolerance)
    if linked_replacements:
        rejections = tables["rejection_events"]
        check("Rejection IDs unique", rejections.rejection_id.duplicated())
        check("Rejections reference receipts", ~rejections.receipt_id.isin(receipts.receipt_id))
        rej = rejections.merge(receipts[["receipt_id", "shipment_id", "rejected_kg"]],
                               on="receipt_id", suffixes=("", "_receipt"))
        check("Rejection matches receipt", (rej.shipment_id != rej.shipment_id_receipt) |
              ((rej.qty_kg - rej.rejected_kg).abs() > tolerance))
        replacements = shipments[shipments.shipment_kind.eq("REPLACEMENT")]
        check("Replacement references original shipment", ~replacements.replaces_shipment_id.isin(shipments.shipment_id))
        check("Replacement references receipt", ~replacements.replaces_receipt_id.isin(receipts.receipt_id))
        check("Replacement references rejection", ~replacements.rejection_id.isin(rejections.rejection_id))
        check("Replacement references return", ~replacements.return_id.isin(returns.return_id) if not replacements.empty else 0)
        if not replacements.empty:
            parents = replacements.merge(rejections, on="rejection_id", suffixes=("", "_reject"))
            check("Replacement matches rejection", (parents.replaces_shipment_id != parents.shipment_id_reject) |
                  (parents.replaces_receipt_id != parents.receipt_id) | (parents.po_id != parents.po_id_reject))
            totals = replacements.groupby("rejection_id").qty_kg.sum()
            allowed = rejections.set_index("rejection_id").qty_kg.reindex(totals.index)
            check("Replacement <= rejected quantity", totals > allowed + tolerance)
            ret = returns.set_index("return_id").reindex(replacements.return_id)
            check("Replacement matches rejected return",
                  (ret.return_kind.to_numpy() != "REJECTED") |
                  (ret.rejection_id.to_numpy() != replacements.rejection_id.to_numpy()))
    trips = tables["vehicle_trips"]
    if not trips.empty:
        check("Vehicle load within capacity", trips.load_kg > trips.capacity_kg + tolerance)
        trips = trips.sort_values(["vehicle_id","dispatch_date"])
        previous = trips.groupby("vehicle_id").available_date.shift()
        check("No overlapping vehicle assignments", previous.notna() &
              (pd.to_datetime(trips.dispatch_date) < pd.to_datetime(previous)))
    tx = tables["inventory_transactions"].sort_values(["material_id","date"], kind="stable")
    running = tx.groupby("material_id").qty_kg.cumsum()
    check("Transaction balance reconciles", (running-tx.balance_kg).abs() > tolerance)
    end_tx = tx.groupby("material_id").qty_kg.sum()
    end_stock = tables["inventory_snapshots"].sort_values("date").groupby("material_id").tail(1).set_index("material_id").on_hand_kg
    check("Closing stock equals ledger", (end_tx-end_stock).abs() > tolerance)
    return checks
