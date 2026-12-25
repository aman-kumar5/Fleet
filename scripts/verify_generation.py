"""Verify full-size runs in temporary directories and write a compact report."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from supplychainiq.db.ingest_v2 import validate_run
from supplychainiq.generation.config import GENERATOR_VERSION


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="supplychainiq-generation-") as tmp:
        root = Path(tmp)
        results = {}
        for name, scenario in (("baseline", "BASELINE"), ("repeat", "BASELINE"),
                               ("combined", "COMBINED_DISRUPTION")):
            folder = root / name
            subprocess.run([sys.executable, "-m", "supplychainiq.generation.run",
                            "--output", str(folder), "--seed", "42", "--scenario", scenario], check=True)
            manifest, frames, _ = validate_run(folder)
            results[name] = {"scenario": scenario, "rows": sum(map(len, frames.values())),
                             "checks": manifest["validation"], "output_hashes": manifest["output_hashes"],
                             "source_hashes": manifest["source_hashes"]}
        same = results["baseline"]["output_hashes"] == results["repeat"]["output_hashes"]
        sources = results["baseline"]["source_hashes"] == results["combined"]["source_hashes"]
        if not same or not sources:
            raise RuntimeError("Reproducibility verification failed")
        report = {"generator_version": GENERATOR_VERSION, "seed": 42, "baseline_repeat_identical": same,
                  "source_hashes_match": sources, "runs": results}
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
