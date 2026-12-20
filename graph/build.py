from langgraph.graph import StateGraph, START, END
from graph.state import GraphState
from graph.nodes import classify_intent,customer_info_node,order_history_node,recommendation_node,policy_node,forecast_node,churn_check_node,compose_node,route_to_nodes,out_of_scope_node


DATA_NODES = ["customer_info", "order_history", "recommendation", "policy", "forecast", "churn_check"]

builder = StateGraph(GraphState)

builder.add_node("classify_intent", classify_intent)
builder.add_node("customer_info", customer_info_node)
builder.add_node("order_history",order_history_node)
builder.add_node("recommendation",recommendation_node)
builder.add_node("policy",policy_node)
builder.add_node("forecast",forecast_node)
builder.add_node("churn_check",churn_check_node)
builder.add_node("compose", compose_node)
builder.add_node("out_of_scope",out_of_scope_node)

builder.add_edge(START, "classify_intent")
builder.add_conditional_edges("classify_intent", route_to_nodes, DATA_NODES + ["out_of_scope"])
for name in DATA_NODES:
    builder.add_edge(name, "compose")
builder.add_edge("compose", END)
builder.add_edge("out_of_scope", END)

app = builder.compile()