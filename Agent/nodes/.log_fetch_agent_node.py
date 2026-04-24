from Agent.utils.alarm_utils import get_logs_for_alarm

def log_fetch_agent_node(state):
    instance_str = state.get("instance")
    raised_time = state.get("raised_time")

    result = get_logs_for_alarm(instance_str, raised_time)

    state.update(result)
    print("State after fetching logs", state)
    return state
