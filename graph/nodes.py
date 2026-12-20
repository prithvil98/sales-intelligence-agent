import config
from langchain_groq import ChatGroq
from graph.state import GraphState
from graph.state import RouterOutput
from tools.customer_tools import get_customer_info,get_order_history,get_days_since_last_order
#from rag.retriever import search_query
from tools.prediction_tools import get_sales_data
import json
from graph.state import Intent

ROUTER_PROMPT = """You route questions for a sales assistant.
Pick every intent needed to answer the question. Use only these intents:

- customer_info: who the customer is (profile, credit limit, outstanding balance)
- order_history: past orders and what they bought
- recommendation: what products to suggest to the customer
- policy: company rules (credit policy, returns, pricing, discounts)
- forecast: expected future demand or quantities
- churn_check: whether the customer has stopped ordering

A question can need more than one intent. If none apply (for example, weather or jokes), return an empty list.

Question: {query}"""


def classify_intent(state: GraphState) -> dict:
    for attempt in range(2):
        try:
            llm = ChatGroq(model=config.LLM_MODEL, temperature=0).with_structured_output(RouterOutput,method="json_schema")
            result = llm.invoke(ROUTER_PROMPT.format(query=state["query"]))
            return {"intents": result.intents}
        except Exception:
            pass

    return {"intents": []}

def customer_info_node(state):
    data = get_customer_info(state["cust_cd"])
    return {"results": [{"intent": "customer_info", "data": data}]}

def order_history_node(state):
    data = get_order_history(state["cust_cd"])
    return {"results": [{"intent": "order_history", "data": data}]}

def churn_check_node(state):
    days = get_days_since_last_order(state["cust_cd"])
    if days >= config.CHURN_RISK_DAYS:
        status = "churn_risk"
    elif days >= config.CHURN_WARNING_DAYS:
        status = "warning"
    else:
        status = "active"
    data = {"days_since_last_order": days, "status": status}
    return {"results": [{"intent": "churn_check", "data": data}]}

def policy_node(state):
    from rag.retriever import search_query
    chunks = search_query(state["query"])
    return {"results": [{"intent": "policy", "data": {"chunks": chunks}}]}
        
def forecast_node(state):
    data = get_sales_data(state["cust_cd"])
    return {"results": [{"intent": "forecast", "data": {"products": data}}]}
    

def recommendation_node(state):
    products = get_sales_data(state["cust_cd"])
    ranked = sorted(products, key=lambda p: p["l3m_mean"], reverse=True)
    top = ranked[:3]
    data = {"top_products": [{"PRD_CD": p["PRD_CD"], "PRD_DESC": p["PRD_DESC"], "l3m_mean": p["l3m_mean"]} for p in top]}
    return {"results": [{"intent": "recommendation", "data": data}]}

COMPOSE_PROMPT = """You are a sales assistant. Answer the question using ONLY the facts below.
Quote numbers exactly as given. If a fact is missing, say so. Do not invent anything.
Write in plain sentences, without quote marks around values.
Keep it short and give one practical suggestion for the salesperson.
Suggestions must be simple actions such as calling or visiting the customer. Never mention discounts, prices or offers unless they appear in the facts.

Question: {query}

Facts:
{facts}"""

def compose_node(state):
    facts = json.dumps(state["results"], indent=2, default=str)
    llm = ChatGroq(model=config.LLM_MODEL, temperature=0)
    reply = llm.invoke(COMPOSE_PROMPT.format(query=state["query"], facts=facts))
    return {"answer": reply.content}

INTENT_TO_NODE = {
    Intent.customer_info:  "customer_info",
    Intent.order_history:  "order_history",
    Intent.recommendation: "recommendation",
    Intent.policy:         "policy",
    Intent.forecast:       "forecast",
    Intent.churn_check:    "churn_check",
}

def route_to_nodes(state):
    nodes = [INTENT_TO_NODE[i] for i in state["intents"]]
    return nodes or ["out_of_scope"]

def out_of_scope_node(state):
    return {"answer": "I can only help with customer, order, policy and forecast questions."}