from flask import Blueprint, request, jsonify
from datetime import timedelta
from dateutil import parser

from utils.alarm_utils import (
    get_credentials,
    extract_ip,
    fetch_logs,
    construct_log_filename,
    save_logs_to_file,
)
from utils.llm_utils import process_logs_with_llm, build_llm_prompt

#  Define the Blueprint
alarm_resolution_api = Blueprint('alarm_resolution_api', __name__)

@alarm_resolution_api.route("/llm-api/resolve-alarm", methods=["POST"])
def resolve_alarm():
    if not request.is_json:
        return jsonify({"error": "Request must be in JSON format"}), 400

    data = request.get_json()

    alarm_id = data.get("alarmId", "N/A")
    summary = data.get("summary", "No summary provided")
    description = data.get("description", "No description provided")
    severity = data.get("severity", "Unknown")
    instance_str = data.get("instance")
    raised_time = data.get("raisedTime")
    mountpoint = data.get("mountpoint", "/mnt")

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

    prompt = build_llm_prompt(
        alarm_id=alarm_id,
        summary=summary,
        description=description,
        severity=severity,
        instance=instance_str,
        raised_time_str=raised_time,
        mountpoint=mountpoint,
        log_context=logs
    )

    response = process_logs_with_llm(
        filename,
        project_name="logs",
        prompt=prompt
    )

    return jsonify({"resolution": response}), 200
