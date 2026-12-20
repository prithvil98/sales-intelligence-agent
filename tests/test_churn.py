from rules.churn import churn_status

# Policy (config.py, from credit_policy.txt "Churn and Recovery Actions"):
# under 31 days = active | 31-44 = warning | 45 or more = churn risk.
# The tests come in pairs on each side of a threshold (30/31 and 44/45),
# because that is where a wrong > or >= would show up.


def test_recent_order_is_active():
    assert churn_status(7) == "active"


def test_day_30_is_still_active():
    assert churn_status(30) == "active"


def test_day_31_is_warning():
    assert churn_status(31) == "warning"


def test_day_44_is_still_warning():
    assert churn_status(44) == "warning"


def test_day_45_is_churn_risk():
    assert churn_status(45) == "churn_risk"
