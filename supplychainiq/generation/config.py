from dataclasses import asdict, dataclass
from datetime import date


GENERATOR_VERSION = "2.4.0"
SCENARIOS = ("BASELINE", "HIGH_DEMAND", "SUPPLIER_DISRUPTION", "TRANSPORT_DISRUPTION",
             "QUALITY_ISSUE", "FUEL_COST_INCREASE", "COMBINED_DISRUPTION",
             "LEAD_TIME_INCREASE", "SHIPMENT_DELAY", "CAPACITY_REDUCTION", "ALTERNATIVE_SUPPLIER")


@dataclass(frozen=True)
class GenerationConfig:
    seed: int = 42
    start: str = "2026-10-01"
    end: str = "2026-12-23"
    scenario: str = "BASELINE"
    scrap_rate: float = .02
    rework_rate: float = .01
    demand_growth: float = .18
    rejection_rate: float = .012
    partial_probability: float = .25
    cancellation_probability: float = .02
    return_probability: float = .01
    delivery_retry_probability: float = .02
    retry_delay_days: int = 2
    review_days: int = 7
    target_days: int = 14
    disruption_days: int = 14
    extra_transit_days: int = 5
    supplier_id: int | None = None
    max_replacement_attempts: int = 2
    replacement_delay_days: int = 2
    capacity_reduction: float = .30

    def validate(self) -> None:
        if self.scenario not in SCENARIOS:
            raise ValueError("Unknown scenario")
        if date.fromisoformat(self.end) < date.fromisoformat(self.start):
            raise ValueError("End must follow start")
        for name in ("scrap_rate", "rework_rate", "demand_growth", "rejection_rate",
                     "partial_probability", "cancellation_probability", "return_probability",
                     "delivery_retry_probability", "capacity_reduction"):
            if not 0 <= getattr(self, name) <= 1:
                raise ValueError(f"{name} must be between 0 and 1")
        if min(self.review_days, self.target_days, self.disruption_days,
               self.extra_transit_days, self.retry_delay_days) < 1:
            raise ValueError("Day parameters must be positive")
        if self.target_days < self.review_days:
            raise ValueError("Target must cover the review period")
        if self.max_replacement_attempts < 0 or self.replacement_delay_days < 1:
            raise ValueError("Invalid replacement policy")

    def as_dict(self) -> dict:
        return asdict(self)
