# /home/genaidevassetv1/testing_agent/testing2.3vd/Agent/nodes/sql_agent_nlp.py

from typing import Dict, Any
from Agent.state_definitions import GraphState
from Agent.utils.nl_to_sql_utils import get_infra_details_via_nl_query

def sql_agent_node(state: GraphState) -> Dict[str, Any]:
    """
    LangGraph node: Uses the NL-to-SQL utility to get infrastructure details
    and updates the state.
    """
    print("---Executing NL-to-SQL Agent Node (Clean)---")

    alarm_info = state.get("alarm_info", {})
    instance_ip = alarm_info.get("instance")

    if not instance_ip:
        print("Error: 'instance_ip' not found in state.")
        return {"infra_details": {}}

    # Call the single utility function that handles all the logic
    infra_details = get_infra_details_via_nl_query(instance_ip)

    # Check if infra_details were successfully fetched
    if not infra_details:
        print(f"NL-to-SQL Agent: Failed to fetch infra details for {instance_ip}.")
    else:
        print(f"NL-to-SQL Agent: Successfully fetched details for {instance_ip}.")

    # Return the dictionary to update the graph state
    return {"infra_details": infra_details}
