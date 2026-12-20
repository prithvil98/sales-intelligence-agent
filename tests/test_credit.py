from rules.credit import credit_decision

# Every test uses a credit limit of 20,000, so the outstanding amount maps to
# a utilization we can read at a glance (10,000 = 0.50, 14,000 = 0.70, ...).
# Thresholds come from credit_policy.txt via config.py; the boundary tests are
# the important ones, because a wrong > or >= only shows up on the exact value.


def test_below_70_percent_takes_full_order():
    assert credit_decision(10000, 20000)["band"] == "full_order"


def test_exactly_70_percent_flags_supervisor():
    assert credit_decision(14000, 20000)["band"] == "flag_supervisor"


def test_exactly_85_percent_collects_payment():
    assert credit_decision(17000, 20000)["band"] == "collect_payment"


def test_collect_amount_is_half_of_outstanding():
    assert credit_decision(17000, 20000)["collect_amount"] == 8500


def test_exactly_95_percent_is_not_blocked():
    assert credit_decision(19000, 20000)["band"] == "collect_payment"


def test_above_95_percent_is_credit_block():
    assert credit_decision(19001, 20000)["band"] == "credit_block"
