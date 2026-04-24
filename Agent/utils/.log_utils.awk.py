import json
import os
import re
import paramiko
from datetime import timedelta
from dateutil import parser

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

def build_awk_cmd(log_path, from_time):
    """
    Builds an awk command to filter logs from a specific timestamp onwards.
    This version correctly handles log entries spanning multiple days by
    converting log line timestamps and the 'from_time' into comparable
    Unix timestamps.
    """
    date_str = from_time.strftime("%b %e")
    start_str = from_time.strftime("%H:%M:%S")

    return f"""
awk '{{
    time_pattern = "([A-Z][a-z]{{2}} [ 0-9]{{1,2}} [0-9]{{2}}:[0-9]{{2}}:[0-9]{{2}})"
    if (match($0, time_pattern, arr)) {{
        split(arr[1], dt, " ")
        month = dt[1]
        day = dt[2]
        split(dt[3], t, ":")
        hour = t[1]
        minute = t[2]
        second = t[3]
        
        current_year = strftime("%Y")
        
        log_date = mktime(sprintf("%s %s %s %s %s %s", current_year, (index("JanFebMarAprMayJunJulAugSepOctNovDec", month)+2)/3, day, hour, minute, second))
        from_date = mktime(sprintf("%s %s %s %s %s %s", current_year, (index("JanFebMarAprMayJunJulAugSepOctNovDec", "{date_str.split()[0]}")+2)/3, "{date_str.split()[1]}", "{start_str.split(':')[0]}", "{start_str.split(':')[1]}", "{start_str.split(':')[2]}"))
        
        if (log_date >= from_date) print $0
    }}
}}' {log_path}
"""

def fetch_logs(vm_ip, username, password, from_time=None):
    """
    Connects to a VM via SSH and fetches logs using the awk command.
    """
    try:
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        ssh.connect(vm_ip, username=username, password=password, timeout=10)

        def run_cmd(cmd):
            stdin, stdout, stderr = ssh.exec_command(cmd)
            return stdout.read().decode("utf-8")

        if from_time:
            syslog_cmd = build_awk_cmd("/var/log/syslog", from_time)
            authlog_cmd = build_awk_cmd("/var/log/auth.log", from_time)
            kernlog_cmd = build_awk_cmd("/var/log/kern.log", from_time)

            logs = {
                "syslog": run_cmd(syslog_cmd),
                "authLog": run_cmd(authlog_cmd),
                "kernLog": run_cmd(kernlog_cmd)
            }
        else:
            logs = {"error": "Invalid time window, 'from_time' is required."}

        ssh.close()
        print("printing fetched logs:", logs)
        return logs

    except Exception as e:
        return {"error": str(e)}

def construct_log_filename(ip_key, dt, log_dir="/home/genaidevassetv1/testing_agent/testing2.3/logs"):
    safe_ip = ip_key.replace(".", "_")
    timestamp = dt.strftime("%Y%m%d_%H%M%S")
    os.makedirs(log_dir, exist_ok=True)
    return os.path.join(log_dir, f"{safe_ip}_{timestamp}.txt")

def save_logs_to_file(filename, logs):
    print("saving logs to file:", filename)
    with open(filename, "w") as f:
        f.write("=== Syslog ===\n")
        for line in logs.get("syslog", "").splitlines():
            f.write(f"{line}\n")
        f.write("\n=== Auth Log ===\n")
        for line in logs.get("authLog", "").splitlines():
            f.write(f"{line}\n")
        f.write("\n=== Kernel Log ===\n")
        for line in logs.get("kernLog", "").splitlines():
            f.write(f"{line}\n")

def get_logs_for_alarm(instance_str, raised_time):
    """
    Main function to fetch logs for a given alarm event.
    """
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
        dt = parser.parse(raised_time)
        from_time = dt - timedelta(minutes=5)
    except Exception as e:
        response["response"] = f"Invalid raised_time format: {raised_time}. Error: {str(e)}"
        return response

    logs = fetch_logs(
        creds["instance"],
        creds["username"],
        creds["password"],
        from_time
    )

    filename = construct_log_filename(ip_key, dt)
    save_logs_to_file(filename, logs)

    response.update({
        "log_filename": filename,
        "logs": logs,
        "response": "Logs successfully fetched and saved"
    })

    return response