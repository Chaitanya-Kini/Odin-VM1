from Agent.state_definitions import GraphState
from Agent.utils.llm_utils import get_log_index

def parse_and_index_node(state: GraphState):
    # Retrieve the file path and project name from the state
    file_path = state.get("logs_info", {}).get("log_filename")
    project_name = "logs"

    if not file_path:
        print("Error: Log file path not found in state.")
        return {}

    # Call the utility function to get the index
    print("creating index")
    index = get_log_index(file_path, project_name)

    if index:
        print(f"Successfully created index for log file: {file_path}")
        return {"index": index}
    else:
        print("Failed to create index.")
        return {}
