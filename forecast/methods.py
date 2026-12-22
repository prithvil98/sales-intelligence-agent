"""Three simple, explainable forecast methods.

Each takes a monthly series (oldest -> newest) and returns the forecast for the NEXT
month, or None if the series is too short for that method.
"""
import config


def weighted_moving_average(series, window=3):
    """Average of the last `window` months, recent months weighted more (1, 2, 3, ...)."""
    if len(series) < window:
        return None
    recent = series[-window:]
    weights = range(1, window + 1)
    return sum(w * x for w, x in zip(weights, recent)) / sum(weights)


def exponential_smoothing(series, alpha):
    """Running average that reacts faster to recent months when alpha is larger."""
    if not series:
        return None
    level = series[0]
    for x in series[1:]:
        level = alpha * x + (1 - alpha) * level
    return level


def seasonal_naive(series, season=None):
    """Next month = the same month one year ago. Needs at least a year of history."""
    season = season or config.FORECAST_SEASON
    if len(series) < season:
        return None
    return series[len(series) - season]


# name -> function of one argument (the series). Seasonal is flagged because it
# only joins the backtest when there is enough history to score it fairly.
METHODS = {
    "weighted_moving_average": lambda s: weighted_moving_average(s, 3),
    "exponential_smoothing_0.3": lambda s: exponential_smoothing(s, 0.3),
    "exponential_smoothing_0.6": lambda s: exponential_smoothing(s, 0.6),
    "seasonal_naive": seasonal_naive,
}
SEASONAL_METHODS = {"seasonal_naive"}

# What each method means in plain words, so the answer can justify a number
# without the LLM inventing an explanation.
METHOD_BASIS = {
    "weighted_moving_average": "the last 3 months, weighting recent months more",
    "exponential_smoothing_0.3": "a running average that follows recent months slowly",
    "exponential_smoothing_0.6": "a running average that follows recent months closely",
    "seasonal_naive": "the same month last year",
    "average_of_history": "a simple average (too little history to test other methods)",
}
