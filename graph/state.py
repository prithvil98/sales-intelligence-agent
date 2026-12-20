from enum import Enum
from pydantic import BaseModel
from typing import Annotated, TypedDict
import operator
import config
from langchain_groq import ChatGroq

class Intent(str,Enum):
    customer_info="customer_info"
    order_history="order_history"
    recommendation="recommendation"
    policy="policy"
    forecast="forecast"
    churn_check="churn_check"

class RouterOutput(BaseModel):
    intents:list[Intent]



class GraphState(TypedDict):
    query:str
    cust_cd:str
    intents:list[Intent]
    results:Annotated[list[dict],operator.add]
    answer:str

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
    llm = ChatGroq(model=config.LLM_MODEL, temperature=0).with_structured_output(RouterOutput)
    result = llm.invoke(ROUTER_PROMPT.format(query=state["query"]))
    return {"intents": result.intents}



