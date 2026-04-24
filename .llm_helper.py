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
