# /home/genaidevassetv1/logesh/fieldOps/Fieldops/main_workflow_graph.py

from langgraph.graph import START, StateGraph, END
from Fieldops.state_definitions import GraphState
from Fieldops.agents.router_agent import router_agent_node
from Fieldops.agents.sql_agent import sql_agent_node
from Fieldops.agents.vector_agent import vector_agent_node
from Fieldops.agents.general_llm_agent import general_llm_agent_node
from Fieldops.utils.db_utils import get_db_schema


# Define the primary conditional edge function from router_agent
def route_decision(state: GraphState) -> str:
    """
    LangGraph conditional edge function from router_agent.
    Routes based on the 'next_agent_to_call' decision from the router_agent.
    """
    decision = state.get("next_agent_to_call")
    print(f"Workflow Router: LLM decision tag: {decision}") # This is the raw tag from the LLM

    # We return the exact string name of the node that corresponds to the LLM's decision.
    # These strings MUST match the names used in workflow.add_node() below.
    if decision == "SQL_AGENT":
        return "sql_agent_handler"
    elif decision == "VECTOR_AGENT":
        return "vector_agent_handler"
    elif decision == "GENERAL_LLM":
        return "general_llm_handler"
    else:
        # Fallback for unexpected LLM output from router_agent
        print(f"Workflow Router: Unexpected decision tag '{decision}'. Defaulting to general_llm_handler.")
        state["response"] = "I'm having trouble understanding your request's specific intent. Let me try a general answer." # Add a response for the user
        state["agent"] = "system" # Set agent to system for error handling
        return "general_llm_handler"


# Define the secondary conditional edge function from sql_agent
def should_fallback_to_vector(state: GraphState) -> str:
    """
    LangGraph conditional edge function from sql_agent.
    Returns "vector_agent_handler" if the SQL agent was NOT successful in answering the query,
    OR if it was successful but only returned partial/related information (based on heuristics).
    Returns "end" otherwise.
    """
    sql_success = state.get("sql_success", False)
    sql_got_partial_info = state.get("sql_got_partial_info", False)

    if not sql_success or sql_got_partial_info:
        # CORRECTED LINE BELOW: Completed the f-string
        print(f"SQL Fallback: SQL agent was NOT fully successful (Success: {sql_success}, Partial: {sql_got_partial_info}). Transitioning to general_llm_handler.")
        # Changed to general_llm_handler as per our latest design, where general_llm handles partial info from SQL
        return "general_llm_handler"
    else:
        print("SQL Fallback: SQL agent was successful and likely complete. Transitioning to end.")
        return END # This is the LangGraph END object


# Define the LangGraph graph structure
workflow = StateGraph(state_schema=GraphState)

# Add nodes for the agents
# These are the actual string names that LangGraph registers for each node.
# The route_decision function MUST return one of these exact strings.
workflow.add_node("router_agent_handler", router_agent_node)
workflow.add_node("sql_agent_handler", sql_agent_node)
workflow.add_node("vector_agent_handler", vector_agent_node)
workflow.add_node("general_llm_handler", general_llm_agent_node)


# Set the entry point to the router agent
workflow.set_entry_point("router_agent_handler")


# Add the primary conditional edge from router_agent_handler
workflow.add_conditional_edges(
    "router_agent_handler", # Source node
    route_decision          # Function that returns the *name of the next node*
)

# Existing conditional edge from sql_agent_handler (secondary fallback)
# Note: Changed to general_llm_handler based on previous discussions where general_llm handles partial info
workflow.add_conditional_edges("sql_agent_handler", should_fallback_to_vector)


# All other agents lead to END
# Only vector_agent_handler and general_llm_handler should lead to END.
# sql_agent_handler now conditionally routes either to general_llm_handler or END.
workflow.add_edge("vector_agent_handler", END)
workflow.add_edge("general_llm_handler", END)


# Compile the graph
graph = None
try:
    graph = workflow.compile()
    print("LangGraph compiled successfully.")
except Exception as e:
    print(f"FATAL ERROR: Could not compile LangGraph: {e}")