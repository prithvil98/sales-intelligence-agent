from forecast.backtest import backtest, confidence
from forecast.engine import forecast_series
from forecast.methods import exponential_smoothing, seasonal_naive, weighted_moving_average


# ---- methods: small series where the answer can be worked out by hand ----

def test_weighted_moving_average_weights_recent_months_more():
    # (1*10 + 2*20 + 3*30) / (1+2+3) = 140 / 6
    assert round(weighted_moving_average([10, 20, 30]), 2) == 23.33


def test_weighted_moving_average_needs_three_months():
    assert weighted_moving_average([10, 20]) is None


def test_exponential_smoothing_of_flat_series_is_that_value():
    assert exponential_smoothing([5, 5, 5, 5], 0.5) == 5


def test_exponential_smoothing_follows_recent_months_more_with_higher_alpha():
    series = [10, 10, 10, 30]
    assert exponential_smoothing(series, 0.6) > exponential_smoothing(series, 0.3)


def test_seasonal_naive_returns_same_month_last_year():
    series = list(range(1, 13))          # 12 months: 1..12
    assert seasonal_naive(series) == 1   # next month = same month a year ago


def test_seasonal_naive_needs_a_full_year():
    assert seasonal_naive([1, 2, 3]) is None


# ---- backtest ----

def test_backtest_of_too_short_series_is_empty():
    assert backtest([5, 5, 5, 5]) == {}


def test_backtest_excludes_seasonal_without_enough_history():
    scores = backtest([10] * 10)
    assert "seasonal_naive" not in scores
    assert "weighted_moving_average" in scores


def test_backtest_includes_seasonal_with_enough_history():
    assert "seasonal_naive" in backtest([10] * 24)


# ---- engine: picks the right method on obvious patterns ----

def test_repeating_yearly_pattern_picks_seasonal_naive():
    year = [10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 50, 50]
    result = forecast_series(year + year)   # two identical years
    assert result["method"] == "seasonal_naive"
    assert result["forecast_qty"] == 10


def test_flat_series_forecasts_that_value_with_high_confidence():
    result = forecast_series([20] * 24)
    assert result["forecast_qty"] == 20
    assert result["confidence"] == "High"


def test_short_history_falls_back_to_average_with_low_confidence():
    result = forecast_series([40, 50])
    assert result["method"] == "average_of_history"
    assert result["forecast_qty"] == 45
    assert result["confidence"] == "Low"


def test_forecast_is_never_negative():
    assert forecast_series([0, 0, 0, 0, 0, 0, 0])["forecast_qty"] >= 0


# ---- confidence bands (thresholds in config.py) ----

def test_high_confidence_needs_long_history_and_low_error():
    assert confidence(history_months=20, mae=2, recent_mean=20) == "High"


def test_long_history_but_larger_error_is_medium():
    assert confidence(history_months=20, mae=8, recent_mean=20) == "Medium"


def test_large_error_is_low():
    assert confidence(history_months=20, mae=15, recent_mean=20) == "Low"


def test_short_history_cannot_be_high_even_with_tiny_error():
    assert confidence(history_months=8, mae=0.1, recent_mean=20) == "Medium"


def test_no_score_is_low():
    assert confidence(history_months=20, mae=None, recent_mean=20) == "Low"
