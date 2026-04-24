# Agent/nodes/node00_log_path_selector.py

from ..state_definitions import GraphState
from ..utils.llm_utils import decide_log_paths
from typing import List

def log_path_selector_node(state: GraphState):
    """
    This node uses the LLM to select the most relevant log paths based on
    the alarm info and rich infrastructure details.
    """
    print("---Executing Log Path Selector Node---")
    
    alarm_info = state.get("alarm_info", {})
    infra_details = state.get("infra_details", {}) # Get the new infra details
    
    if not alarm_info:
        print("Error: 'alarm_info' not found in state.")
        return {"relevant_log_paths": ["/var/log/syslog"]}

    # Pass both alarm_info and infra_details to the LLM
    suggested_paths: List[str] = decide_log_paths(alarm_info, infra_details)
    print(f"Agent decided to fetch logs from: {suggested_paths}")

    return {"relevant_log_paths": suggested_paths}