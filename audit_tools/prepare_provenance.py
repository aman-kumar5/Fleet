"""Create non-destructive provenance overlays; never rewrite the baseline."""
from pathlib import Path
import json
import pandas as pd
from extract_baseline import sha256

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "baseline/data"
DEST = ROOT / "derived/provenance_v1"


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    log = []
    flags_path = SOURCE / "master/data_quality_flags.csv"
    flags = pd.read_csv(flags_path)
    flags["data_source"] = "DERIVED_FROM_REAL_MASTER"
    out = DEST / "data_quality_flags.csv"
    flags.to_csv(out, index=False)
    log.append({"source": str(flags_path.relative_to(ROOT)), "source_sha256": sha256(flags_path),
                "output": out.name, "output_sha256": sha256(out), "change": "Correct provenance label only"})
    candidates_path = SOURCE / "simulation_entities/sim_suppliers.csv"
    candidates = pd.read_csv(candidates_path)
    if not candidates.qualification_status.eq("NOT_QUALIFIED").all():
        raise ValueError("Candidate status must remain NOT_QUALIFIED")
    candidates["qualification_source"] = "SYNTHETIC_GENERATOR"
    candidates["candidate_type"] = "SIMULATED"
    candidates["simulated_flag"] = True
    candidates["approval_required"] = True
    candidates["data_source"] = "SYNTHETIC_CANDIDATE"
    out = DEST / "sim_suppliers.csv"
    candidates.to_csv(out, index=False)
    log.append({"source": str(candidates_path.relative_to(ROOT)), "source_sha256": sha256(candidates_path),
                "output": out.name, "output_sha256": sha256(out),
                "change": "Add explicit simulated qualification metadata; preserve NOT_QUALIFIED"})
    (DEST / "transformation_log.json").write_text(json.dumps(log, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
