from flask import Blueprint, request, jsonify
from langgraph.graph import Graph  # Import your compiled graph
from Agent.main_workflow_graph import graph
from Agent.state_definitions import GraphState

alarm_resolution_api = Blueprint("alarm", __name__)

@alarm_resolution_api.route("/llm-api/resolve-alarm", methods=["POST"])
def resolve_alarm():
    if not request.is_json:
        return jsonify({"error": "Request must be in JSON format"}), 400

    data = request.get_json()
    print("Incoming alerts payload", data)

    initial_state: GraphState = {
        "alarm_id": data.get("alarmId"),
        "summary": data.get("summary"),
        "description": data.get("description"),
        "severity": data.get("severity"),
        "instance": data.get("instance"),
        "raised_time": data.get("raisedTime"),
        "mountpoint": data.get("mountpoint", "/mnt"),
        "user_prompt": "",  # Optional if used
        "project_name": "logs",  # Replace with context name if needed
    }

    #  Run graph and get output
    try:
        print("invoking graph with initial states: ", initial_state)
        result_state = graph.invoke(initial_state)
        return jsonify({
            "resolution": result_state.get("response", "No response generated")
        }), 200
    except Exception as e:
        return jsonify({"error": f"Graph execution failed: {str(e)}"}), 500
