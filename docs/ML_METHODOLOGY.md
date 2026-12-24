# Forecast methodology

The prototype compares seasonal naive with a seven-day season, exponential level smoothing, Croston SBA and TSB. Parameters are fixed prototype assumptions.

Each material requires at least 28 consecutive daily observations ending at the snapshot date. Three chronological, nonoverlapping seven-day holdouts compare MAE, RMSE, WAPE and bias. The model with the lowest holdout MAE produces a 91-day forecast. WAPE is unavailable when actual demand sums to zero.

Demand classification uses average inter-demand interval and squared coefficient of variation. The thresholds are prototype conventions. Evaluations occur on demand and are not persisted. LightGBM and calibrated intervals remain unimplemented. Holdout selection can be optimistic and requires independent validation before operational use.
