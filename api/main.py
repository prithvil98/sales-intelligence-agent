from fastapi import FastAPI
from pydantic import BaseModel
from tools.customer_tools import get_customer_info
import sys
import os
from graph.run import run_graph, pre_visit_brief, churn_risk_check

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

app = FastAPI(title="Sales Intelligence API")

class AskRequest(BaseModel):
    cust_cd: str
    query: str

class CustomerRequest(BaseModel):
    cust_cd: str


#Main endpoint with cust_cd and query to get the answer
@app.post("/ask")
def ask_question(request: AskRequest):
    return {"answer": run_graph(request.cust_cd, request.query)}

@app.post("/pre-visit-brief")
def visit_brief(request: CustomerRequest):
    return {"brief": pre_visit_brief(request.cust_cd)}

@app.post("/churn-risk")
def churn_risk(request: CustomerRequest):
    return {"churn_risk": churn_risk_check(request.cust_cd)}

@app.get("/customer/{cust_cd}")
def customer_info(cust_cd: str):
    result = get_customer_info(cust_cd=cust_cd)
    return result