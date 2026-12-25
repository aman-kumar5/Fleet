"""Deterministic inventory calculations for versioned prototype views."""
from dataclasses import dataclass
from math import ceil, isfinite
from typing import Iterable


def nonnegative(value: float, name: str) -> float:
    if not isfinite(value) or value < 0:
        raise ValueError(f"{name} must be finite and nonnegative")
    return value


@dataclass(frozen=True)
class InventoryPosition:
    on_hand: float
    reserved: float
    open_inbound: float
    backorders: float = 0

    @property
    def available(self) -> float:
        nonnegative(self.on_hand, "on_hand")
        nonnegative(self.reserved, "reserved")
        if self.reserved > self.on_hand:
            raise ValueError("reserved cannot exceed on_hand")
        return self.on_hand - self.reserved

    @property
    def position(self) -> float:
        return (self.available + nonnegative(self.open_inbound, "open_inbound")
                - nonnegative(self.backorders, "backorders"))

    def days_of_cover(self, daily_demand: float) -> float | None:
        demand = nonnegative(daily_demand, "daily_demand")
        available = self.available
        return available / demand if demand else None


def calendar_daily_mean(recorded_daily_demand: Iterable[float], window_days: int) -> float:
    """Missing days represent zero demand. Caller supplies only in-window daily totals."""
    if window_days <= 0:
        raise ValueError("window_days must be positive")
    values = [nonnegative(v, "daily demand") for v in recorded_daily_demand]
    if len(values) > window_days:
        raise ValueError("more daily totals than calendar days")
    return sum(values) / window_days


def reorder_point(lead_time_days: float, daily_demand: float, safety_stock: float,
                  review_period_days: float = 0) -> float:
    return ((nonnegative(lead_time_days, "lead_time_days") +
             nonnegative(review_period_days, "review_period_days")) *
            nonnegative(daily_demand, "daily_demand") +
            nonnegative(safety_stock, "safety_stock"))


def round_order(quantity: float, moq: float, lot: float) -> float:
    """Round a positive requirement up to whole lots while respecting MOQ."""
    nonnegative(quantity, "quantity")
    nonnegative(moq, "moq")
    if nonnegative(lot, "lot") == 0:
        raise ValueError("lot must be positive")
    return ceil(max(quantity, moq) / lot) * lot if quantity else 0
