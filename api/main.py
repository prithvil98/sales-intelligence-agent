from fastapi import FastAPI
from pydantic import BaseModel
from tools.customer_tools import get_customer_info
import sys
import os
from graph.build import app as graph_app

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

app = FastAPI(title="Sales Intelligence API")

class AskRequest(BaseModel):
    cust_cd: str
    query: str

class CustomerRequest(BaseModel):
    cust_cd: str


def run_graph(cust_cd, query):
    result = graph_app.invoke({"query": query, "cust_cd": cust_cd, "results": []})
    return result["answer"]

#Main endpoint with cust_cd and query to get the answer
@app.post("/ask")
def ask_question(request: AskRequest):
    return {"answer": run_graph(request.cust_cd, request.query)}

@app.post("/pre-visit-brief")
def visit_brief(request: CustomerRequest):
    return {"brief": run_graph(request.cust_cd, "Give a pre-visit brief: customer profile and credit, recent orders, churn status, recommended products, and expected demand.")}

@app.post("/churn-risk")
def churn_risk(request: CustomerRequest):
    return {"churn_risk": run_graph(request.cust_cd, "Is this customer at risk of churning?")}

@app.get("/customer/{cust_cd}")
def customer_info(cust_cd: str):
    result = get_customer_info(cust_cd=cust_cd)
    return result