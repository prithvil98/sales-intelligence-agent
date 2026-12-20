import config

# What each band means for the salesperson, in the policy's words
# (credit_policy.txt). Set once here so the LLM never has to guess it.
BAND_ACTIONS = {
    "full_order": "Take the full order.",
    "flag_supervisor": "Order allowed, but flag it to the supervisor.",
    "collect_payment": "Collect at least 50% of the outstanding balance before taking the order.",
    "credit_block": "Do not take a new order until the outstanding balance is reduced.",
}

def credit_decision(outstanding, limit):
    utilization = outstanding / limit
    if utilization > config.CREDIT_BLOCK_UTILIZATION:
        band = "credit_block"
    elif utilization >= config.CREDIT_COLLECT_UTILIZATION:
        band = "collect_payment"
    elif utilization >= config.CREDIT_FLAG_UTILIZATION:
        band = "flag_supervisor"
    else:
        band = "full_order"
    collect_amount = outstanding * config.CREDIT_COLLECT_FRACTION if band == "collect_payment" else 0
    return {
        "utilization": round(utilization, 3),
        "band": band,
        "collect_amount": collect_amount,
        "action": BAND_ACTIONS[band],
    }