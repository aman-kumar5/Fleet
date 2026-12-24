"""Deterministic statistical forecasts with chronological rolling-origin evaluation."""
from math import sqrt
from statistics import mean, variance

MODELS = ("SEASONAL_NAIVE", "ETS_LEVEL", "CROSTON_SBA", "TSB")


def classify(values):
    positive = [v for v in values if v > 0]
    if not positive:
        return "NO_DEMAND"
    adi = len(values) / len(positive)
    cv2 = (variance(positive) / mean(positive) ** 2) if len(positive) > 1 else 0
    return ("INTERMITTENT" if cv2 < .49 else "LUMPY") if adi >= 1.32 else (
        "SMOOTH" if cv2 < .49 else "ERRATIC")


def predict(values, horizon, model):
    if model == "SEASONAL_NAIVE":
        return [values[-7:][i % 7] for i in range(horizon)]
    alpha = .2
    if model == "ETS_LEVEL":
        level = values[0]
        for value in values[1:]:
            level = alpha * value + (1-alpha) * level
        return [max(0, level)] * horizon
    if model == "CROSTON_SBA":
        size = interval = None
        gap = 0
        for value in values:
            gap += 1
            if value > 0:
                size = value if size is None else alpha * value + (1-alpha) * size
                interval = gap if interval is None else alpha * gap + (1-alpha) * interval
                gap = 0
        return [0 if size is None else (1-alpha/2) * size / interval] * horizon
    if model == "TSB":
        probability, size = 0.0, 0.0
        for value in values:
            probability = alpha * (value > 0) + (1-alpha) * probability
            if value > 0:
                size = value if size == 0 else alpha * value + (1-alpha) * size
        return [probability * size] * horizon
    raise ValueError("Unknown forecast model")


def metrics(actual, predicted):
    errors = [p-a for a, p in zip(actual, predicted)]
    denominator = sum(abs(a) for a in actual)
    return {"mae": mean(abs(e) for e in errors), "rmse": sqrt(mean(e*e for e in errors)),
            "wape": sum(abs(e) for e in errors) / denominator if denominator else None,
            "bias": mean(errors)}


def evaluate(values, horizon=91):
    # Three nonoverlapping seven-day holdouts. Each fit sees only its prefix.
    if len(values) < 28:
        return {"status": "INSUFFICIENT_DATA", "required_days": 28, "observed_days": len(values)}
    scores = {}
    for model in MODELS:
        actual, predicted = [], []
        for origin in (len(values)-21, len(values)-14, len(values)-7):
            actual.extend(values[origin:origin+7])
            predicted.extend(predict(values[:origin], 7, model))
        scores[model] = metrics(actual, predicted)
    best = min(MODELS, key=lambda m: scores[m]["mae"])
    return {"status": "AVAILABLE", "classification": classify(values), "selected_model": best,
            "model_version": "prototype-statistical-1", "selection_metric": "MAE",
            "validation": "3 chronological 7-day holdouts", "metrics": scores,
            "forecast": predict(values, horizon, best)}
