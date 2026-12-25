"""Isolated, reproducible scenario comparisons over frozen source inputs."""
from dataclasses import replace
from datetime import date, timedelta
import json
from uuid import uuid4

import pandas as pd
from sqlalchemy import select

from .db.models import SimulationRun
from .generation.config import GenerationConfig
from .generation.reconciliation import reconcile
from .generation.run import INPUTS, SOURCE, digest, load_inputs
from .generation.simulator import simulate


def summarize(tables, terms=None):
    consumption = tables["consumption"]
    history = tables["inventory_snapshots"].sort_values("date")
    snapshots = history.groupby("material_id").tail(1)
    unmet = consumption.groupby("material_id").unmet_kg.sum()
    first_shortage = consumption[consumption.unmet_kg > .001].groupby("material_id").date.min()
    minimum = history.groupby("material_id").on_hand_kg.min()
    weekly = history.assign(week=pd.to_datetime(history.date).dt.to_period("W").astype(str)).groupby(
        ["material_id", "week"], sort=True).tail(1)
    series = {int(m): [{"date": r.date, "on_hand_kg": float(r.on_hand_kg)} for r in group.itertuples()]
              for m, group in weekly.groupby("material_id")}
    suppliers = ({int(m): sorted(int(s) for s in group.supplier_id.unique())
                  for m, group in terms.groupby("material_id")} if terms is not None else {})
    materials = [{"material_id": int(r.material_id), "closing_stock_kg": float(r.on_hand_kg),
                  "minimum_stock_kg": float(minimum[r.material_id]),
                  "first_shortage_date": first_shortage.get(r.material_id),
                  "inventory_depletion": series.get(int(r.material_id), []),
                  "listed_supplier_ids": suppliers.get(int(r.material_id), []),
                  "qualification_status": "UNKNOWN",
                  "unmet_kg": max(0, float(unmet.get(r.material_id, 0)))} for r in snapshots.itertuples()]
    detail = tables["requirement_detail"].merge(consumption[["date", "material_id", "required_kg", "unmet_kg"]],
                                                on=["date", "material_id"], suffixes=("", "_total"))
    detail["short_fraction"] = (detail.unmet_kg / detail.required_kg_total.replace(0, float("nan"))).fillna(0).clip(0, 1)
    risk = detail.groupby("production_order_id").short_fraction.max()
    production = tables["production_daily"]
    at_risk = float((production.planned_pieces * production.production_order_id.map(risk).fillna(0)).sum())
    ships = tables["shipments"]
    delays = []
    for sh in ships.itertuples():
        if (isinstance(getattr(sh, "arrival_date", None), str)
                and isinstance(getattr(sh, "planned_dispatch", None), str) and getattr(sh, "lead_days", None)):
            expected = date.fromisoformat(sh.planned_dispatch) + timedelta(days=int(sh.lead_days) - int(sh.lead_days)//3)
            delays.append(max(0, (date.fromisoformat(sh.arrival_date) - expected).days))
    orders = tables["purchase_orders"]
    trips = tables["vehicle_trips"]
    return {"unmet_kg": max(0, float(consumption.unmet_kg.sum())),
            "closing_stock_kg": float(snapshots.on_hand_kg.sum()),
            "procurement_cost_inr": float((orders.ordered_kg * orders.unit_price_inr).sum()) if len(orders) else 0,
            "transport_cost_inr": float(trips.estimated_cost_inr.sum()) if len(trips) else 0,
            "production_pieces_at_risk_proxy": at_risk,
            "completed_shipments": len(delays), "mean_estimated_delay_days": sum(delays)/len(delays) if delays else None,
            "materials": materials}


def run_scenario(session, config: GenerationConfig):
    config.validate()
    if config.scenario == "BASELINE":
        raise ValueError("Select a disruption scenario for comparison")
    # Verify the source files against the frozen archive manifest before use.
    from .db.ingest import ROOT
    frozen = json.loads((ROOT / "reports/baseline_hashes.json").read_text(encoding="utf-8"))
    expected = {r["file"]: r["sha256"] for r in frozen["files"]}
    hashes = {name: digest(SOURCE / name) for name in INPUTS.values()}
    if any(expected.get("data/" + name) != value for name, value in hashes.items()):
        raise ValueError("Source hash mismatch")
    inputs = load_inputs(config)
    summaries = {}
    for name, cfg in (("baseline", replace(config, scenario="BASELINE")), ("scenario", config)):
        tables = simulate(cfg, **inputs)
        checks = reconcile(tables)
        if any(c["status"] != "PASS" for c in checks):
            raise ValueError(f"{name} reconciliation failed")
        summaries[name] = summarize(tables, inputs["terms"])
    base, scenario = summaries["baseline"], summaries["scenario"]
    fields = ("unmet_kg", "closing_stock_kg", "procurement_cost_inr", "transport_cost_inr",
              "production_pieces_at_risk_proxy", "completed_shipments", "mean_estimated_delay_days")
    base_materials = {r["material_id"]: r for r in base["materials"]}
    affected = []
    for material in scenario["materials"]:
        original = base_materials[material["material_id"]]
        delta = material["unmet_kg"] - original["unmet_kg"]
        if abs(delta) > .001 or abs(material["closing_stock_kg"] - original["closing_stock_kg"]) > .001:
            affected.append({"material_id": material["material_id"], "unmet_delta_kg": delta,
                             "closing_stock_delta_kg": material["closing_stock_kg"] - original["closing_stock_kg"],
                             "first_shortage_date": material["first_shortage_date"],
                             "listed_alternatives": material["listed_supplier_ids"],
                             "qualification_status": "UNKNOWN"})
    results = {**summaries, "delta": {k: scenario[k]-base[k] if scenario[k] is not None and base[k] is not None
                                     else None for k in fields}, "affected_materials": affected,
               "provenance": "SIMULATED_SCENARIO", "status": "AVAILABLE",
               "assumptions": ["Prototype sourcing uses listed, unverified relationships",
                               "Costs and transport are simulated estimates",
                               "Production at risk is a proportional BOM shortage proxy, not measured production loss",
                               "Delivery delay uses simulated lead-time estimates, not approved promised dates",
                               "Listed alternatives are unverified and require qualification"],
               "uncertainty": "Single paired seed; no confidence interval"}
    row = SimulationRun(run_id=str(uuid4()), configuration=config.as_dict(), source_hashes=hashes, results=results)
    session.add(row)
    session.flush()
    return row


def list_runs(session):
    return session.scalars(select(SimulationRun).order_by(SimulationRun.created_at.desc()).limit(100)).all()
