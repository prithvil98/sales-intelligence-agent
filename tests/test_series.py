from forecast.series import fill_months


def test_skipped_month_becomes_zero():
    assert fill_months({"2026-01": 10, "2026-03": 5}, "2026-01", "2026-03") == [10, 0, 5]


def test_series_crosses_a_year_boundary():
    series = fill_months({"2026-12": 4, "2027-01": 6}, "2026-11", "2027-02")
    assert series == [0, 4, 6, 0]


def test_start_and_end_months_are_both_included():
    assert len(fill_months({}, "2026-01", "2026-12")) == 12


def test_single_month_series():
    assert fill_months({"2026-05": 9}, "2026-05", "2026-05") == [9]


def test_no_orders_gives_all_zeros():
    assert fill_months({}, "2026-01", "2026-03") == [0, 0, 0]
