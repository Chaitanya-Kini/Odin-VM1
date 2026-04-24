from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import timedelta
from dateutil import parser

# ✅ Fixed syntax: split into two proper import lines
from utility import (
    get_credentials,
    extract_ip,
    fetch_logs,
    construct_log_filename,
    save_logs_to_file,
)
from llm_helper import process_logs_with_llm

app = Flask(__name__)
CORS(
    app,
    resources={
        r"/*": {
            "origins": [
                "https://20.235.70.173:4300",
                "http://172.191.128.215:4444"
            ]
        }
    },
    supports_credentials=True
)

@app.route("/llm-api/resolve-alarm", methods=["POST"])
def resolve_alarm():
    if not request.is_json:
        return jsonify({"error": "Request must be in JSON format"}), 400

    data = request.get_json()
    instance_str = data.get("instance")
    raised_time = data.get("raisedTime")

    ip_key = extract_ip(instance_str)
    if not ip_key:
        return jsonify({"error": f"Invalid instance identifier: {instance_str}"}), 400

    creds = get_credentials(ip_key)
    if not creds:
        return jsonify({"error": f"Credentials not found for IP: {ip_key}"}), 404

    try:
        dt = parser.isoparse(raised_time)
        from_time = dt - timedelta(minutes=5)
        to_time = dt + timedelta(minutes=2)
    except Exception as e:
        return jsonify({"error": f"Invalid raisedTime format: {raised_time}. Error: {str(e)}"}), 400

    logs = fetch_logs(
        creds["instance"],
        creds["username"],
        creds["password"],
        from_time,
        to_time
    )

    filename = construct_log_filename(ip_key, dt)
    save_logs_to_file(filename, logs)

    prompt = (
        "Tell what all can be the exact reason of disk usage high on /mnt mountpoint on openNMSVM..."
    )

    response = process_logs_with_llm(
        filename,
        project_name="logs",
        prompt=prompt
    )

    return jsonify({"resolution": response}), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=4444, debug=True)
