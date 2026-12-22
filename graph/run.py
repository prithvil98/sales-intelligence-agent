"""One place that runs the graph, so the API and the Streamlit UI behave identically."""
from graph.build import app as graph_app

PRE_VISIT_BRIEF_QUERY = (
    "Give a pre-visit brief: customer profile and credit, recent orders, "
    "churn status, recommended products, and expected demand."
)
CHURN_QUERY = "Is this customer at risk of churning?"


def run_graph(cust_cd, query):
    result = graph_app.invoke({"query": query, "cust_cd": cust_cd, "results": []})
    return result["answer"]


def pre_visit_brief(cust_cd):
    return run_graph(cust_cd, PRE_VISIT_BRIEF_QUERY)


def churn_risk_check(cust_cd):
    return run_graph(cust_cd, CHURN_QUERY)
