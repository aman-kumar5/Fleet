"""Generate a new, immutable V2 run from the frozen baseline."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import pandas as pd
from .config import GenerationConfig, SCENARIOS, GENERATOR_VERSION
from .simulator import simulate
from .reconciliation import reconcile

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "baseline/data"
INPUTS = {"plan":"synthetic/production_plan.csv", "bom":"synthetic/bill_of_materials.csv",
          "terms":"synthetic/supplier_material_terms.csv", "vehicles":"synthetic/vehicles.csv",
          "routes":"synthetic/routes.csv", "snapshots":"synthetic/inventory_monthly_snapshot.csv",
          "pairs":"master/material_suppliers.csv"}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_inputs(config: GenerationConfig) -> dict:
    frames = {key: pd.read_csv(SOURCE / path) for key, path in INPUTS.items()}
    terms = frames["terms"].merge(frames["pairs"][["material_id","supplier_id"]],
                                   on=["material_id","supplier_id"], how="left", indicator=True)
    if not terms["_merge"].eq("both").all():
        raise ValueError("Commercial terms include an unlisted supplier relationship")
    previous = (pd.Timestamp(config.start)-pd.Timedelta(days=1)).date().isoformat()
    opening = frames["snapshots"][frames["snapshots"].snapshot_date.eq(previous)]
    if opening.empty:
        raise ValueError("Start must follow an available month-end inventory snapshot")
    return {"plan":frames["plan"], "bom":frames["bom"], "terms":frames["terms"],
            "opening":opening.set_index("material_id").on_hand_kg.to_dict(),
            "vehicles":frames["vehicles"], "routes":frames["routes"]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--config", type=Path, help="JSON prototype assumptions")
    parser.add_argument("--seed", type=int)
    parser.add_argument("--start")
    parser.add_argument("--end")
    parser.add_argument("--scenario", choices=SCENARIOS)
    args = parser.parse_args()
    values = json.loads(args.config.read_text(encoding="utf-8")) if args.config else {}
    values.update({k:v for k,v in vars(args).items() if k in {"seed","start","end","scenario"} and v is not None})
    config = GenerationConfig(**values)
    config.validate()
    output = args.output.resolve()
    baseline = (ROOT / "baseline").resolve()
    if output == baseline or baseline in output.parents:
        raise ValueError("Output must be outside the baseline")
    inputs = load_inputs(config)
    tables = simulate(config, **inputs)
    checks = reconcile(tables)
    output.mkdir(parents=True, exist_ok=False)
    for name, frame in tables.items():
        frame = frame.copy()
        frame["data_source"] = "SYNTHETIC_OPERATIONAL"
        frame["dataset_version"] = "v2"
        frame.to_csv(output / f"{name}.csv", index=False)
    metadata = {
        "dataset_version":"v2", "generator_version":GENERATOR_VERSION, "seed":config.seed,
        "run_id":output.name, "random_input_policy":"SHA256 event-keyed streams, version 1",
        "generated_at_utc":datetime.now(timezone.utc).isoformat(), "configuration":config.as_dict(),
        "source_hashes":{path:digest(SOURCE/path) for path in INPUTS.values()},
        "generator_hashes":{p.name:digest(p) for p in sorted(Path(__file__).parent.glob("*.py"))},
        "output_hashes":{p.name:digest(p) for p in sorted(output.glob("*.csv"))},
        "transformations":["Daily plan from monthly synthetic plan and BOM",
                           "Opening stock from prior month-end snapshot; no inherited inbound or reservations",
                           "Simulated sourcing from listed relationships, qualification unverified",
                           "Daily reservations consumed immediately; unmet demand is not carried as a backorder",
                           "Confirmed inbound represents simulated outstanding orders",
                           "Estimated transport cost assumes INR 12/km; fuel scenario adds 25%",
                           "Accepted returns move stock; rejected returns do not enter stock",
                           "Rejected receipts may trigger linked replacements up to the configured attempt limit",
                           "Random inputs use stable event keys; unmatched scenario events have independent draws"],
        "validation":checks, "status":"PASS" if all(c["status"]=="PASS" for c in checks) else "FAIL"}
    (output/"run_metadata.json").write_text(json.dumps(metadata,indent=2),encoding="utf-8")
    print(f"{output}: {metadata['status']} ({len(checks)} checks)")
    if metadata["status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
