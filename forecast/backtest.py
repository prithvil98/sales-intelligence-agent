"""Pick the best method per product by predicting months we already know.

Walk-forward backtest: for each recent month t, forecast it using only the months
before t, then compare with what really happened. The method with the lowest average
error (MAE) wins. Every method is scored on the SAME months, so the comparison is fair.
"""
import config
from forecast.methods import METHODS, SEASONAL_METHODS


def backtest(series):
    """{method_name: MAE} scored on the last few known months, or {} if too short."""
    n = len(series)
    start = max(config.FORECAST_MIN_TRAIN, n - config.FORECAST_TEST_MONTHS)
    test_points = range(start, n)
    if len(test_points) < config.FORECAST_MIN_TRAIN:
        return {}

    scores = {}
    for name, method in METHODS.items():
        # Seasonal naive needs a full year before the FIRST test month.
        if name in SEASONAL_METHODS and start < config.FORECAST_SEASON:
            continue
        errors = []
        for t in test_points:
            predicted = method(series[:t])
            if predicted is None:
                break
            errors.append(abs(predicted - series[t]))
        else:
            scores[name] = sum(errors) / len(errors)
    return scores


def confidence(history_months, mae, recent_mean):
    """High / Medium / Low from history length and relative backtest error."""
    if mae is None or recent_mean is None or recent_mean <= 0:
        return "Low"
    rel_error = mae / recent_mean
    if (history_months >= config.FORECAST_HIGH_MIN_HISTORY
            and rel_error <= config.FORECAST_HIGH_MAX_REL_ERROR):
        return "High"
    if (history_months >= config.FORECAST_MED_MIN_HISTORY
            and rel_error <= config.FORECAST_MED_MAX_REL_ERROR):
        return "Medium"
    return "Low"
