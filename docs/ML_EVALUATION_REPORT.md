# Forecast model evaluation report

## Current implementation

**Status: Partially implemented.** The current forecasting module compares seasonal naive, exponential level smoothing, Croston SBA and TSB. It requires at least 28 consecutive daily observations ending at the selected snapshot. Three chronological, nonoverlapping seven-day holdouts report MAE, RMSE, WAPE and bias. The selected model forecasts 91 days. Intermittent demand classification informs the candidate models.

## Verification

The Python test suite passed 45 tests, skipped one PostgreSQL-dependent unit case, and passed 11 subtests. Existing forecast unit tests cover insufficient and invalid history and the model baseline. PostgreSQL integration passed separately. No aggregate per-model accuracy numbers are reported here because the service evaluates per material on request and does not persist a full evaluation run.

## Gaps

- The current three holdouts cover seven-day horizons only.
- Evaluation records are not persisted or keyed by model, dataset and configuration.
- Independent 14-day, 28-day and 91-day evaluation is absent.
- Prediction intervals and empirical coverage are not implemented.
- LightGBM is not implemented.
- Production readiness is not established by model selection or a low error metric.

## Next evaluation design

Persist an evaluation ID, dataset and material IDs, model and version, training/evaluation windows, horizon, origin, parameters, metrics, timestamp and status. Use multiple chronological origins where history supports them. Do not coerce insufficient history into a score. Compare candidates against existing baselines. Evaluate interval coverage and width on independent periods before displaying uncertainty bounds.
