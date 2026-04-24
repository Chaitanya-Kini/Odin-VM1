from Agent.state_definitions import GraphState
from Agent.utils.llm_utils import build_llm_prompt

def create_prompt_node(state: GraphState):
    print("---Executing Create Prompt Node---")
    
    # Retrieve both alarm_info and infra_details from the state
    alarm_info = state.get("alarm_info", {})
    infra_details = state.get("infra_details", {})
    
    if not alarm_info:
        print("Error: 'alarm_info' not found in state.")
        return {}

    # Call the utility function, passing both dictionaries
    prompt = build_llm_prompt(alarm_info=alarm_info, infra_details=infra_details)
    print("prompt", prompt)
    
    # Return a dictionary to update the state with the new prompt
    return {"prompt": prompt}