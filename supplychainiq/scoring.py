"""Prototype supplier score components with explicit missing evidence."""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class ScoreWeights:
    delivery: float = .30
    quality: float = .25
    price: float = .25
    lead_consistency: float = .10
    capacity: float = .10


def supplier_score(profile, weights=ScoreWeights(), evidence=None):
    raw_weights = vars(weights)
    if any(not isfinite(v) or v < 0 for v in raw_weights.values()) or not sum(raw_weights.values()):
        raise ValueError("Score weights must be finite, nonnegative and have a positive sum")
    total = sum(raw_weights.values())
    normalized = {name: value / total for name, value in raw_weights.items()}
    components = {"delivery": profile["on_time_pct"],
                  "quality": 100-profile["rejected_pct"] if profile["rejected_pct"] is not None else None,
                  "price": None, "lead_consistency": None, "capacity": None}
    components.update({k: v for k, v in (evidence or {}).items() if k in components})
    weighted = [(value, normalized[name]) for name, value in components.items() if value is not None]
    coverage = sum(weight for _, weight in weighted)
    return {"components": components, "weights": normalized, "evidence_coverage": coverage,
            "score": sum(v*w for v, w in weighted) / coverage if coverage else None,
            "status": "COMPLETE" if coverage >= 1-1e-9 else "PARTIAL" if coverage else "INSUFFICIENT_DATA",
            "qualification_status": profile["qualification_status"],
            "qualification_history": None,
            "missing_components": [name for name, value in components.items() if value is None],
            "basis": "Available components reweighted; prototype weights require domain approval",
            "sourcing_eligible": False}
