from langgraph.graph import StateGraph, START, END
from Agent.state_definitions import GraphState

# Import all the nodes you've created
from Agent.nodes.sql_agent_nlp import sql_agent_node 
from Agent.nodes.node00_log_path_selector import log_path_selector_node
from Agent.nodes.node01_log_fetch_agent import log_fetch_agent_node
from Agent.nodes.node02_parse_and_index import parse_and_index_node
from Agent.nodes.node03_create_prompt import create_prompt_node
from Agent.nodes.node04_get_resolution import get_resolution_node

# Initialize the graph with your defined state
workflow = StateGraph(GraphState)

# Add the new SQL agent node first
workflow.add_node("sql_agent", sql_agent_node)
# Add all your other nodes to the workflow
workflow.add_node("log_path_selector", log_path_selector_node)
workflow.add_node("fetch_logs", log_fetch_agent_node)
workflow.add_node("index_logs", parse_and_index_node)
workflow.add_node("create_prompt", create_prompt_node)
workflow.add_node("get_resolution", get_resolution_node)

# Define the sequence of the workflow with the new SQL agent node
workflow.add_edge(START, "sql_agent")
workflow.add_edge("sql_agent", "log_path_selector")
workflow.add_edge("log_path_selector", "fetch_logs")
workflow.add_edge("fetch_logs", "index_logs")
workflow.add_edge("index_logs", "create_prompt")
workflow.add_edge("create_prompt", "get_resolution")
workflow.add_edge("get_resolution", END)

# Compile the workflow into a runnable graph
graph = workflow.compile()
