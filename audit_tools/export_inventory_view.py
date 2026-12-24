"""Export a non-destructive, versioned inventory view from the baseline."""
from pathlib import Path
import pandas as pd
from supplychainiq.inventory import InventoryPosition, calendar_daily_mean

ROOT = Path(__file__).resolve().parents[1]
AS_OF = pd.Timestamp("2026-12-23")


def main():
    data = ROOT / "baseline/data/synthetic"
    stock = pd.read_csv(data / "inventory_current.csv")
    demand = pd.read_csv(data / "material_consumption.csv", parse_dates=["date"])
    rows = []
    for window in (7, 28, 56):
        selected = demand[demand.date.between(AS_OF-pd.Timedelta(days=window-1), AS_OF)]
        daily = selected.groupby(["material_id","date"]).demand_qty_kg.sum()
        groups = {key: values.tolist() for key, values in daily.groupby(level=0)}
        for item in stock.itertuples():
            pos = InventoryPosition(item.on_hand_kg, item.reserved_kg, item.on_order_kg)
            mean = calendar_daily_mean(groups.get(item.material_id, []), window)
            rows.append({"material_id": item.material_id, "as_of_date": str(AS_OF.date()),
                         "window_days": window, "method": "available / calendar demand",
                         "on_hand_kg": pos.on_hand, "reserved_kg": pos.reserved,
                         "available_kg": pos.available, "open_inbound_kg": pos.open_inbound,
                         "inventory_position_kg": pos.position, "daily_demand_kg": mean,
                         "days_of_cover": pos.days_of_cover(mean),
                         "data_source": "SYNTHETIC_OPERATIONAL", "view_version": "v1"})
    output = ROOT / "derived/inventory_v1"
    output.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(output / "inventory_cover.csv", index=False)
    print(f"Exported {len(rows)} derived inventory rows.")


if __name__ == "__main__":
    main()
