"""Separate operational, inference and offline evaluation data loading."""
from pathlib import Path
import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "baseline/data"
LATENT = {"latent_on_time_probability", "latent_lot_pass_probability"}


def validate_features(frame: pd.DataFrame) -> None:
    forbidden = [c for c in frame.columns if c.lower().startswith("latent_") or c.lower() in LATENT]
    if forbidden:
        raise ValueError(f"Evaluation-only columns in operational features: {forbidden}")


def load_operational(table: str, purpose: str = "inference") -> pd.DataFrame:
    if purpose not in {"training", "inference"}:
        raise ValueError("Use the separate offline evaluation loader")
    allowed = {p.stem: p for folder in ("master", "synthetic")
               for p in (DATA / folder).glob("*.csv")}
    if table not in allowed:
        raise ValueError(f"Unknown operational table: {table}")
    frame = pd.read_csv(allowed[table])
    validate_features(frame)
    return frame


def load_offline_evaluation() -> pd.DataFrame:
    """For controlled offline evaluation only. Never feed this into features."""
    return pd.read_csv(DATA / "ground_truth/supplier_latent.csv")


def require_qualified_candidates(frame: pd.DataFrame) -> None:
    """Reject candidates in an operational procurement input."""
    if "qualification_status" not in frame or not frame.qualification_status.eq("QUALIFIED").all():
        raise ValueError("Procurement requires explicit QUALIFIED status")
