from Agent.utils.log_utils import get_logs_for_alarm
from Agent.state_definitions import GraphState

def log_fetch_agent_node(state: GraphState):

    alarm_info = state.get("alarm_info", {})
    relevant_log_paths = state.get("relevant_log_paths", [])

    # Access the details from the alarm_info dictionary
    instance_str = alarm_info.get("instance")
    raised_time = alarm_info.get("raisedTime")

    result = get_logs_for_alarm(instance_str, raised_time, relevant_log_paths)
    return {"logs_info": result}
