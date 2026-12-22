"""Forecast engine: code computes the numbers, the LLM only explains them."""
import config
from forecast.backtest import backtest, confidence
from forecast.methods import METHODS, METHOD_BASIS
from forecast.series import load_series, forecast_month


def forecast_series(series):
    """Best-method forecast for the next month of one product's monthly series."""
    history = len(series)
    scores = backtest(series)
    recent = series[-config.FORECAST_TEST_MONTHS:]
    recent_mean = sum(recent) / len(recent) if recent else 0

    if not scores:
        # Too little history to score any method: plain average, and say so.
        value = sum(series) / history if history else 0
        return {
            "forecast_qty": round(max(value, 0), 1),
            "method": "average_of_history",
            "basis": METHOD_BASIS["average_of_history"],
            "backtest_mae": None,
            "relative_error": None,
            "history_months": history,
            "confidence": "Low",
        }

    best = min(scores, key=scores.get)
    value = METHODS[best](series)
    mae = scores[best]
    return {
        "forecast_qty": round(max(value, 0), 1),
        "method": best,
        "basis": METHOD_BASIS[best],
        "backtest_mae": round(mae, 1),
        "relative_error": round(mae / recent_mean, 2) if recent_mean > 0 else None,
        "history_months": history,
        "confidence": confidence(history, mae, recent_mean),
    }


def forecast_customer(cust_cd):
    """Forecast for every product the customer buys, biggest quantities first."""
    products = []
    for prd_cd, entry in load_series(cust_cd).items():
        result = forecast_series(entry["series"])
        result["PRD_CD"] = prd_cd
        result["PRD_DESC"] = entry["desc"]
        result["last_3_months"] = entry["series"][-3:]
        products.append(result)
    products.sort(key=lambda p: p["forecast_qty"], reverse=True)
    return {"forecast_month": forecast_month(), "products": products}
