"""Write ingestion outcomes without changing transaction ownership."""
import json
from pathlib import Path


def emit_report(report: dict, path: Path | None = None):
    content = json.dumps(report, indent=2)
    if path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content + "\n", encoding="utf-8")
    print(content)


def failed_report(version: str, error: ValueError):
    # A failed validation aborts the entire transaction. The number of invalid
    # source rows may be unknown, so do not report a fabricated rejection count.
    return {"status": "FAILED", "dataset_version": version, "inserted": 0, "updated": 0,
            "skipped": 0, "rejected": None, "error": str(error)}
