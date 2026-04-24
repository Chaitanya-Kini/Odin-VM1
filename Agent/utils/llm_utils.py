from typing import Dict, Any, List
from Agent.utils.llm.LlamaIndexManager import clsLlamaIndexManager
from llama_index.core.indices.vector_store import VectorStoreIndex
from llama_index.core import Settings
import json

def get_log_index(file_path: str, project_name: str):
    instance = clsLlamaIndexManager.get_instance()
    try:
        index = instance.run_ingest2(file_path, project_name)
        return index
    except Exception as e:
        print(f"Failed to create index: {e}")
        return None

def build_llm_prompt(alarm_info: Dict[str, Any], infra_details: Dict[str, Any] = None) -> str:
    """
    Constructs a prompt for querying the LLM based on alarm metadata and full infrastructure details.
    """
    alarm_id = alarm_info.get("alarmId")
    summary = alarm_info.get("summary")
    description = alarm_info.get("description")
    severity = alarm_info.get("severity")
    instance = alarm_info.get("instance")
    raised_time_str = alarm_info.get("raisedTime")

    # Check if infra_details is available
    if infra_details:
        # Use json.dumps to format the entire dictionary
        infra_details_str = json.dumps(infra_details, indent=2)
    else:
        infra_details_str = "No infrastructure details available."

    return f"""You are an expert Linux System Administrator specializing in troubleshooting and incident resolution. Your task is to analyze provided information and
deliver a comprehensive solution.

You will receive the following structured input:

<alert_description>
Alarm ID: {alarm_id}
Summary: {summary}
Description: {description}
Instance: {instance}
Raised Time: {raised_time_str}
Severity: {severity}
</alert_description>

<infrastructure_details>
{infra_details_str}
</infrastructure_details>

Based on the provided `alert_description` and `infrastructure_details`, and 'context' provide the following:

1.  **Root Cause Analysis (Brief Summary):** A concise explanation (1-3 sentences) of the underlying cause of the issue.

2.  **Step-by-Step Resolution Plan:** Numbered, actionable instructions for a system administrator to follow to resolve the issue. Be precise and clear.

3.  **Key Resolution Commands:** A list of the most impactful commands that either resolved the issue or would resolve it, including any necessary arguments. Explain
briefly what each command achieves in this context.

**Constraints:**
* Respond in plain text.
* Ensure all instructions are clear, unambiguous, and directly actionable.
* Prioritize common Linux troubleshooting practices.

You are a Linux troubleshooting expert, use only the context provided , if answer is not there , just say so.
"""

def query_llm_for_resolution(index: VectorStoreIndex, prompt: str) -> str:
    """
    Queries the LLM to get a resolution based on the prompt and the log index.
    """
    try:
        query_engine = index.as_query_engine()
        resolution = str(query_engine.query(prompt))
        return resolution
    except Exception as e:
        print(f"Failed to query LLM: {e}")
        return f"Failed to generate a resolution: {e}"

def decide_log_paths(alarm_info: Dict[str, Any], infra_details: Dict[str, Any] = None) -> List[str]:
    """
    Uses the LLM to decide which log paths are relevant for the given alarm,
    now with enhanced infrastructure details.
    """
    summary = alarm_info.get("summary", "")
    description = alarm_info.get("description", "")

    # Extract details from the new infra_details dictionary
    os_name = infra_details.get("os_details", {}).get("name", "Unknown OS") if infra_details else "Unknown OS"
    applications = infra_details.get("applications", {}) if infra_details else {}

    # Construct a more detailed prompt
    applications_list = ", ".join(app for app_list in applications.values() for app in app_list)

    prompt = f"""
    You are an expert Linux system administrator. A user is experiencing the following alert on a server with these specifications:
    - **Operating System:** {os_name}
    - **Applications Running:** {applications_list}

    **Alert Information:**
    Summary: {summary}
    Description: {description}

    Based on this information, which Linux log files would be most relevant for troubleshooting?

    Provide your answer as a JSON array of strings ONLY. Do not include any other text, explanations, or formatting. The entire response must be a single JSON array.
    Example Response:
    ["/var/log/syslog", "/var/log/nginx/error.log"]
    """

    try:
        instance = clsLlamaIndexManager.get_instance()
        response = Settings.llm.complete(prompt).text
        log_paths = json.loads(response)
        if not isinstance(log_paths, list) or not all(isinstance(p, str) for p in log_paths):
            raise ValueError("LLM response was not a valid list of strings.")
        return log_paths

    except Exception as e:
        print(f"Error deciding log paths with LLM: {e}")
        return ["/var/log/syslog"]
