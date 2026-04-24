# alarm_resolve3.py

from flask import Blueprint, request, jsonify
from Agent.main_workflow_graph import graph
from Agent.state_definitions import GraphState
from Agent.utils.log_utils import extract_real_instance_ip # Import the new function

alarm_resolution_api = Blueprint("alarm", __name__)

@alarm_resolution_api.route("/llm-api/resolve-alarm", methods=["POST"])
def resolve_alarm():
    if not request.is_json:
        return jsonify({"error": "Request must be in JSON format"}), 400

    data = request.get_json()
    print("Incoming alerts payload", data)

    # Extract the raw instance string from the payload
    raw_instance_str = data.get("instance")
 
    # Use the utility function to get the real, routable IP
    real_instance_ip = extract_real_instance_ip(raw_instance_str)
    print("real ip", real_instance_ip)

    if not real_instance_ip:
        # If a real IP can't be found, return an error
        print(f"Error: Failed to find a valid instance IP for '{raw_instance_str}'")
        return jsonify({"error": "Failed to find a valid instance IP"}), 400

    # Creating a dictionary with the alarm details
    # The 'instance' key now holds the correct, cleaned IP address
    alarm_info = {
        "alarmId": data.get("alarmId"),
        "summary": data.get("summary"),
        "description": data.get("description"),
        "severity": data.get("severity"),
        "instance": real_instance_ip,
        "raisedTime": data.get("raisedTime"),
        "mountpoint": data.get("mountpoint", "/mnt"),
    }

    # The other fields will be added to the state by the individual nodes.
    initial_state: GraphState = {
        "alarm_info": alarm_info,
    }

    # Run graph and get output
    try:
        print("Invoking graph with initial state:", initial_state)
        result_state = graph.invoke(initial_state)
        return jsonify({
            "resolution": result_state.get("resolution", "No response generated")
        }), 200
    except Exception as e:
        print(f"Graph execution failed: {str(e)}")
        return jsonify({"error": f"Graph execution failed: {str(e)}"}), 500
