# rest/llm_helper.py

from llm.LlamaIndexManager import clsLlamaIndexManager

def process_logs_with_llm(file_path: str, project_name: str, prompt: str) -> str:
    try:
        instance = clsLlamaIndexManager.get_instance()
        index = instance.run_ingest2(file_path, project_name)
        query_engine = index.as_query_engine()
        return str(query_engine.query(prompt))
    except Exception as e:
        return f"LLM query failed: {str(e)}"

def build_llm_prompt(
    alarm_id: str,
    summary: str,
    description: str,
    severity: str,
    instance: str,
    raised_time_str: str,
    mountpoint: str,
    log_context: str
) -> str:
    return f"""You are an expert IT operations assistant specializing in system alarms and their resolution.
Your task is to provide clear, concise, and actionable step-by-step resolution instructions for the given system alarm.
Consider the provided alarm details and any relevant log entries.
Focus on practical troubleshooting and resolution steps that an IT administrator can follow.

Alarm Details:
- Alarm ID: {alarm_id}
- Summary: {summary}
- Description: {description}
- Severity: {severity}
- Instance: {instance}
- Raised Time: {raised_time_str}
- Mountpoint: {mountpoint}

Relevant Log Entries:
{log_context}

Please provide the resolution steps in a numbered list format."""
