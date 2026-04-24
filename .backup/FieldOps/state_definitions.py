# /home/genaidevassetv1/logesh/fieldOps/Fieldops/state_definitions.py

from typing import TypedDict, List, Dict, Union, Tuple, Optional

class GraphState(TypedDict):
    """Represents the state of the LangGraph workflow."""
    user_prompt: str # The original prompt from the user
    project_name: str # The project context for the query
    schema_info: str # Database schema information (for SQL agent)
    refined_prompt: Optional[str] # Refined prompt from SQL agent's initial step
    sql_query: Optional[str] # Generated SQL query
    query_result: Optional[Dict] # Result from SQL query execution
    query_columns: Optional[List[str]] # Columns from SQL query result
    response: Optional[str] # The final user-facing response text
    # CORRECTED LINE BELOW: Combined the comment into a single line
    agent: Optional[str] # Tracks which agent produced the final response ("vector_agent", "sql_agent", "general_llm", "router_agent", "system")
    logged_in_user: str # User who is logged in for personalization
    user: str # Generic user identifier (from URL path)
    vector_response: Optional[str] # Stores the raw Vector Agent's text response
    vector_found_relevant_context: bool # Did the vector agent find relevant source nodes?
    suggestions: List[str] # Stores suggested prompts if query is out of scope
    sql_success: bool # Flag to indicate if SQL processing was successful
    sql_got_partial_info: bool # Flag to indicate if SQL returned partial/related info
    next_agent_to_call: Optional[str] # Stores the decision from the router_agent for routing
    sql_partial_response: Optional[str] # Stores SQL agent's partial response if it didn't fully answer