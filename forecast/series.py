import sqlite3
import config


def fill_months(month_qty, start, end):
    """One quantity per month from start to end (inclusive), 0 for months with no orders.

    month_qty: {"2026-01": 10, "2026-03": 5}   start/end: "YYYY-MM" strings.
    A month the customer skipped is a real zero; leaving it out would inflate every average.
    """
    year, month = int(start[:4]), int(start[5:7])
    series = []
    # "YYYY-MM" strings sort in date order, so <= compares months correctly.
    while f"{year}-{month:02d}" <= end:
        series.append(month_qty.get(f"{year}-{month:02d}", 0))
        month += 1
        if month == 13:
            month = 1
            year += 1
    return series


def last_complete_month():
    """The month before the as-of month ("2026-11" when today is 2026-12-15).

    The as-of month is only partly over, so including it would make every customer
    look like they suddenly ordered less.
    """
    today = config.today()
    year, month = today.year, today.month - 1
    if month == 0:
        year, month = year - 1, 12
    return f"{year}-{month:02d}"


def forecast_month():
    """The month we are forecasting: the one right after the last complete month."""
    year, month = int(last_complete_month()[:4]), int(last_complete_month()[5:7]) + 1
    if month == 13:
        year, month = year + 1, 1
    return f"{year}-{month:02d}"


def load_series(cust_cd):
    """{prd_cd: {"desc": ..., "series": [...]}} for every product the customer bought.

    Each series runs from the product's first order month to the last complete month,
    with zeros for skipped months.
    """
    first_of_as_of_month = config.today().strftime("%Y-%m-01")
    query = """SELECT h.PRD_CD, p.PRD_DESC,
                      strftime('%Y-%m', h.VISIT_DT) AS m, SUM(h.INV_QTY_SML) AS q
               FROM RPT_DAYSLSHISTDTL h
               JOIN MST_PRD p ON h.PRD_CD = p.PRD_CD
               WHERE h.CUST_CD = ? AND h.VISIT_DT < ?
               GROUP BY h.PRD_CD, m"""
    conn = sqlite3.connect(config.DB_PATH)
    try:
        rows = conn.execute(query, (cust_cd, first_of_as_of_month)).fetchall()
    finally:
        conn.close()

    products = {}
    for prd_cd, desc, month, qty in rows:
        entry = products.setdefault(prd_cd, {"desc": desc, "month_qty": {}})
        entry["month_qty"][month] = qty

    end = last_complete_month()
    result = {}
    for prd_cd, entry in products.items():
        start = min(entry["month_qty"])
        result[prd_cd] = {
            "desc": entry["desc"],
            "series": fill_months(entry["month_qty"], start, end),
        }
    return result
