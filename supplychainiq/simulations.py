"""Isolated, reproducible scenario comparisons over frozen source inputs."""
from dataclasses import replace
import json
from uuid import uuid4

from sqlalchemy import select

from .db.models import SimulationRun
from .generation.config import GenerationConfig
from .generation.reconciliation import reconcile
from .generation.run import INPUTS, SOURCE, digest, load_inputs
from .generation.simulator import simulate


def summarize(tables):
    consumption = tables["consumption"]
    snapshots = tables["inventory_snapshots"].sort_values("date").groupby("material_id").tail(1)
    unmet = consumption.groupby("material_id").unmet_kg.sum()
    materials = [{"material_id": int(r.material_id), "closing_stock_kg": float(r.on_hand_kg),
                  "unmet_kg": max(0, float(unmet.get(r.material_id, 0)))} for r in snapshots.itertuples()]
    orders = tables["purchase_orders"]
    trips = tables["vehicle_trips"]
    return {"unmet_kg": max(0, float(consumption.unmet_kg.sum())),
            "closing_stock_kg": float(snapshots.on_hand_kg.sum()),
            "procurement_cost_inr": float((orders.ordered_kg * orders.unit_price_inr).sum()) if len(orders) else 0,
            "transport_cost_inr": float(trips.estimated_cost_inr.sum()) if len(trips) else 0,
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
        summaries[name] = summarize(tables)
    base, scenario = summaries["baseline"], summaries["scenario"]
    fields = ("unmet_kg", "closing_stock_kg", "procurement_cost_inr", "transport_cost_inr")
    results = {**summaries, "delta": {k: scenario[k]-base[k] for k in fields},
               "provenance": "SIMULATED_SCENARIO", "status": "AVAILABLE",
               "assumptions": ["Prototype sourcing uses listed, unverified relationships",
                               "Costs and transport are simulated estimates",
                               "Unmet material is a shortage indicator, not measured production loss"],
               "uncertainty": "Single paired seed; no confidence interval"}
    row = SimulationRun(run_id=str(uuid4()), configuration=config.as_dict(), source_hashes=hashes, results=results)
    session.add(row)
    session.flush()
    return row


def list_runs(session):
    return session.scalars(select(SimulationRun).order_by(SimulationRun.created_at.desc()).limit(100)).all()
