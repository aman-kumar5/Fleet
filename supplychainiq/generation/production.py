"""Seeded daily plans and BOM requirements from synthetic source coefficients."""
import numpy as np
import pandas as pd
from .config import GenerationConfig
from .random_inputs import event_rng


def production_requirements(plan: pd.DataFrame, bom: pd.DataFrame, config: GenerationConfig,
                            ) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    config.validate()
    if (plan.planned_pieces < 0).any() or (bom.kg_per_piece < 0).any():
        raise ValueError("Negative production or BOM coefficient")
    if bom.duplicated(["product_id", "material_id"]).any():
        raise ValueError("Duplicate BOM pair")
    start, end = pd.Timestamp(config.start), pd.Timestamp(config.end)
    daily = []
    growth = 1 + config.demand_growth if config.scenario in {"HIGH_DEMAND", "COMBINED_DISRUPTION"} else 1
    for row in plan.itertuples():
        month = pd.Timestamp(row.month).to_period("M")
        rng = event_rng(config.seed, "production", str(month), str(row.product_id))
        days = pd.date_range(month.start_time, month.end_time.normalize())
        weights = np.array([.25 if d.dayofweek == 6 else 1.0 for d in days])
        weights *= rng.lognormal(0, .10, len(days))
        probabilities = weights / weights.sum()
        pieces = rng.multinomial(round(row.planned_pieces), probabilities)
        if growth != 1:
            extra = event_rng(config.seed, "production_growth", str(month), str(row.product_id))
            pieces += extra.multinomial(round(row.planned_pieces * growth) - round(row.planned_pieces), probabilities)
        daily.extend({"date": d.date().isoformat(), "product_id": row.product_id, "planned_pieces": int(n)}
                     for d, n in zip(days, pieces) if start <= d <= end)
    daily = pd.DataFrame(daily, columns=["date", "product_id", "planned_pieces"])
    if daily.empty:
        raise ValueError("No production plan in requested period")
    daily["production_order_id"] = "V2PROD" + daily.date.str.replace("-","",regex=False) + "_" + daily.product_id
    req = daily.merge(bom[["product_id", "material_id", "kg_per_piece"]], on="product_id", how="left")
    if req.kg_per_piece.isna().any():
        raise ValueError("A planned product has no BOM")
    req["gross_kg"] = req.planned_pieces * req.kg_per_piece
    req["scrap_kg"] = req.gross_kg * config.scrap_rate
    req["rework_kg"] = req.gross_kg * config.rework_rate
    req["required_kg"] = req.gross_kg + req.scrap_kg + req.rework_kg
    detail = req[["production_order_id","date","product_id","material_id","kg_per_piece",
                  "gross_kg","scrap_kg","rework_kg","required_kg"]].copy()
    totals = req.groupby(["date", "material_id"], as_index=False)[
        ["gross_kg", "scrap_kg", "rework_kg", "required_kg"]].sum()
    return daily, totals, detail
