import json
import os
import re
import paramiko
from datetime import datetime, timedelta, timezone
from dateutil import parser
from typing import List

# This constant is no longer used for fetching logs, but can be kept as a fallback if needed.
# LOG_PATHS = [
#       "/var/log/syslog",
#       "/var/log/auth.log",
#       "/var/log/kern.log"
# ]

def extract_ip(instance_str):
    print("extracting ip")
    if instance_str.startswith("localhost"):
        return "localhost"
    match = re.match(r"(\d+\.\d+\.\d+\.\d+)", instance_str)
    return match.group(1) if match else None

def get_credentials(ip_key):
    print("fetching credentials for ip:", ip_key)
    try:
        base_dir = os.path.dirname(__file__)
        credentials_file = os.path.join(base_dir, "vm_credentials.json")
        with open(credentials_file) as f:
            creds = json.load(f)
        return creds.get(ip_key)
    except Exception as e:
        return {}

def extract_real_instance_ip(instance_str: str) -> str | None:
    """
    Extracts the key from the incoming instance string and
    looks up the real IP from the vm_credentials.json file.
    """
    print(f"Attempting to extract real IP from '{instance_str}'")

    # Step 1: Use the existing function to get the key ("localhost" or an IP)
    extracted_key = extract_ip(instance_str)
    
    if not extracted_key:
        print("Could not extract a valid key from instance string.")
        return None

    # Step 2: Use the existing function to get the credentials dictionary
    creds = get_credentials(extracted_key)
    
    # Step 3: Return the 'instance' value from the credentials dictionary
    real_instance_ip = creds.get("instance") if creds else None
    
    if real_instance_ip:
        print(f"Successfully mapped '{instance_str}' to real IP '{real_instance_ip}'")
    else:
        print(f"No real IP found for key '{extracted_key}'.")

    return real_instance_ip

# UPDATED: This function now accepts a list of log_paths
def fetch_logs(vm_ip, username, password, from_time=None, log_paths: List[str] = None):
    retrieved_logs = {}

    # Handle the case where no log paths are provided, e.g., by using a default list
    if not log_paths:
        log_paths = ["/var/log/syslog"]

    try:
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        ssh.connect(vm_ip, username=username, password=password, timeout=10)

        def run_cmd(cmd):
            stdin, stdout, stderr = ssh.exec_command(cmd)
            return stdout.read().decode("utf-8"), stderr.read().decode("utf-8")

        if not from_time:
            return {"error": "Invalid start time"}

        filter_start_time = from_time.astimezone(timezone.utc)
        current_year = datetime.now().year

        for log_path in log_paths:
            output, errors = run_cmd(f"cat {log_path}")
            if errors:
                print(f"Error reading {log_path}: {errors.strip()}")
                continue

            filtered_lines = []
            for line in output.splitlines():
                line_time = None
                try:
                    if len(line) >= 15 and line[3] == ' ' and line[6] == ' ' and line[9] == ':':
                        naive_line_time = datetime.strptime(f"{current_year} {line[:15]}", "%Y %b %d %H:%M:%S")
                        line_time = naive_line_time.replace(tzinfo=timezone.utc)
                except ValueError:
                    pass

                if line_time and line_time >= filter_start_time:
                    filtered_lines.append(line)
                elif not line_time:
                    filtered_lines.append(line)

            retrieved_logs[log_path] = "\n".join(filtered_lines)

        ssh.close()
        print("printing fetched logs:", retrieved_logs)
        return retrieved_logs

    except Exception as e:
        return {"error": str(e)}

def construct_log_filename(ip_key, dt, log_dir="/home/genaidevassetv1/testing_agent/testing2.3vd/logs"):
    safe_ip = ip_key.replace(".", "_")
    timestamp = dt.strftime("%Y%m%d_%H%M%S")
    os.makedirs(log_dir, exist_ok=True)
    return os.path.join(log_dir, f"{safe_ip}_{timestamp}.txt")

def save_logs_to_file(filename, logs):
    print("saving logs to file:", filename)
    with open(filename, "w") as f:
        # UPDATED: Use the keys from the 'logs' dictionary instead of the old constant
        for path in logs.keys():
            f.write(f"=== {path} ===\n")
            for line in logs.get(path, "").splitlines():
                f.write(f"{line}\n")
            f.write("\n")

# UPDATED: This function now accepts a list of log_paths
def get_logs_for_alarm(instance_str, raised_time, relevant_log_paths: List[str]):
    response = {}

    ip_key = extract_ip(instance_str)
    if not ip_key:
        response["response"] = f"Invalid instance identifier: {instance_str}"
        return response

    creds = get_credentials(ip_key)
    if not creds:
        response["response"] = f"Credentials not found for IP: {ip_key}"
        return response

    try:
        dt = parser.isoparse(raised_time)
        from_time = dt - timedelta(minutes=5)
    except Exception as e:
        response["response"] = f"Invalid raised_time format: {raised_time}. Error: {str(e)}"
        return response

    logs = fetch_logs(
        creds["instance"],
        creds["username"],
        creds["password"],
        from_time,
        relevant_log_paths # UPDATED: Pass the dynamic log paths here
    )

    filename = construct_log_filename(ip_key, dt)
    save_logs_to_file(filename, logs)

    response.update({
        "log_filename": filename,
        "logs": logs,
        "response": "Logs successfully fetched and saved"
    })

    return response