"""Prototype supplier score components with explicit missing evidence."""
from dataclasses import dataclass


@dataclass(frozen=True)
class ScoreWeights:
    delivery: float = .30
    quality: float = .25
    price: float = .25
    lead_consistency: float = .10
    capacity: float = .10


def supplier_score(profile, weights=ScoreWeights()):
    components = {"delivery": profile["on_time_pct"],
                  "quality": 100-profile["rejected_pct"] if profile["rejected_pct"] is not None else None,
                  "price": None, "lead_consistency": None, "capacity": None}
    weighted = [(value, getattr(weights, name)) for name, value in components.items() if value is not None]
    coverage = sum(weight for _, weight in weighted)
    return {"components": components, "weights": vars(weights), "evidence_coverage": coverage,
            "score": sum(v*w for v, w in weighted) / coverage if coverage else None,
            "status": "COMPLETE" if coverage == 1 else "PARTIAL" if coverage else "INSUFFICIENT_DATA",
            "qualification_status": profile["qualification_status"],
            "basis": "Available components reweighted; prototype weights require domain approval",
            "sourcing_eligible": False}
