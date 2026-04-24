# util.py

import json
import os
import re
import paramiko

def get_credentials(ip_key, credentials_file="vm_credentials.json"):
    try:
        with open(credentials_file) as f:
            creds = json.load(f)
        return creds.get(ip_key)
    except Exception as e:
        return {}

def extract_ip(instance_str):
    if instance_str.startswith("localhost"):
        return "localhost"
    match = re.match(r"(\d+\.\d+\.\d+\.\d+)", instance_str)
    return match.group(1) if match else None

def build_awk_cmd(log_path, date_str, start_str, end_str):
    return f"""
awk -v date="{date_str}" -v start="{start_str}" -v end="{end_str}" '
$0 ~ date {{
  time_pattern = "([A-Z][a-z]{{2}} [ 0-9]{{1,2}} [0-9]{{2}}:[0-9]{{2}}:[0-9]{{2}})"
  if (match($0, time_pattern, arr)) {{
    split(arr[1], dt, " ")
    split(dt[3], t, ":")
    cur_sec = t[1]*3600 + t[2]*60 + t[3]
    split(start, s, ":")
    start_sec = s[1]*3600 + s[2]*60 + s[3]
    split(end, e, ":")
    end_sec = e[1]*3600 + e[2]*60 + e[3]
    if (cur_sec >= start_sec && cur_sec <= end_sec) print $0
  }}
}}' {log_path}
"""

def fetch_logs(vm_ip, username, password, from_time=None, to_time=None):
    try:
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        ssh.connect(vm_ip, username=username, password=password, timeout=10)

        def run_cmd(cmd):
            stdin, stdout, stderr = ssh.exec_command(cmd)
            return stdout.read().decode("utf-8")

        if from_time and to_time:
            date_str = from_time.strftime("%b %d")
            start_str = from_time.strftime("%H:%M:%S")
            end_str = to_time.strftime("%H:%M:%S")

            logs = {
                "syslog": run_cmd(build_awk_cmd("/var/log/syslog", date_str, start_str, end_str)),
                "authLog": run_cmd(build_awk_cmd("/var/log/auth.log", date_str, start_str, end_str)),
                "kernLog": run_cmd(build_awk_cmd("/var/log/kern.log", date_str, start_str, end_str))
            }
        else:
            logs = {"error": "Invalid time window"}

        ssh.close()
        return logs

    except Exception as e:
        return {"error": str(e)}

def construct_log_filename(ip_key, dt, log_dir="/home/genaidevassetv1/testing_agent/testing2/logs"):
    safe_ip = ip_key.replace(".", "_")
    timestamp = dt.strftime("%Y%m%d_%H%M%S")
    os.makedirs(log_dir, exist_ok=True)
    return os.path.join(log_dir, f"{safe_ip}_{timestamp}.txt")

def save_logs_to_file(filename, logs):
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
