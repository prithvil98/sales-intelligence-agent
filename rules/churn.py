import config

def churn_status(days_since_last_order):
    if days_since_last_order >= config.CHURN_RISK_DAYS:
        return "churn_risk"
    elif days_since_last_order >= config.CHURN_WARNING_DAYS:
        return "warning"
    else:
        return "active"