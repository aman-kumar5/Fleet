"""Summarize validated V2 runs without treating estimates as business facts."""
import argparse
import json
from pathlib import Path
import pandas as pd


def summarize(path: Path) -> dict:
    metadata = json.loads((path/"run_metadata.json").read_text(encoding="utf-8"))
    if metadata["status"] != "PASS":
        raise ValueError(f"Run did not pass reconciliation: {path}")
    consumption = pd.read_csv(path/"consumption.csv")
    receipts = pd.read_csv(path/"receipts.csv")
    trips = pd.read_csv(path/"vehicle_trips.csv")
    return {"run":path.name,"scenario":metadata["configuration"]["scenario"],
            "seed":metadata["seed"],"required_kg":float(consumption.required_kg.sum()),
            "unmet_kg":float(consumption.unmet_kg.sum()),"rejected_kg":float(receipts.rejected_kg.sum()),
            "trip_count":len(trips),"estimated_transport_cost_inr":float(trips.estimated_cost_inr.sum()),
            "provenance":"SIMULATION_OUTPUT"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("runs",nargs="+",type=Path)
    parser.add_argument("--output",required=True,type=Path)
    args = parser.parse_args()
    report = {"note":"Single-seed prototype outputs. Random draws are not paired across scenarios.",
              "runs":[summarize(p) for p in args.runs]}
    with args.output.open("x",encoding="utf-8") as stream:
        json.dump(report,stream,indent=2)
    print(args.output)


if __name__ == "__main__":
    main()
