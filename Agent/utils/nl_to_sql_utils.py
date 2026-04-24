# /home/genaidevassetv1/testing_agent/testing2.3vd/Agent/utils/nl_to_sql_utils.py

import json
from typing import Dict, Any
import ollama

# Assuming these are in Agent/config.py
from Agent.config import LLM_MODEL, LLM_TEMP_SQL_GENERATION, LLM_TEMP_SQL_REFINEMENT
# Assuming these are in Agent/utils/db_utils.py
from Agent.utils.db_utils import execute_query_lg, get_db_schema

def refine_prompt(user_prompt: str, schema_info: str) -> str:
    """Refines a user prompt into a precise instruction for SQL generation."""
    print("NL-to-SQL Utility: Refine prompt...")
    # ... (Keep the rest of the refine_prompt function as is)
    system_prompt = f"""You are an expert at refining user prompts into clear, executable instructions for a SQL query generation model.
    Your goal is to extract the core intent and translate it into a precise, unambiguous instruction for generating a SQL query.
    Consider the provided database schema:
    {schema_info}
    Ensure the refined prompt is direct and ready for SQL generation. Do not include conversational filler.
    User query: {user_prompt}
    Refined Prompt:"""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"Schema: {schema_info}\nUser Prompt: {user_prompt}"},
    ]

    try:
        response = ollama.chat(
            model=LLM_MODEL,
            messages=messages,
            options={"temperature": LLM_TEMP_SQL_REFINEMENT}
        )
        llm_output = response["message"]["content"].strip()
        if llm_output.startswith("Refined Prompt:"):
            return llm_output.replace("Refined Prompt:", "", 1).strip()
        return llm_output
    except Exception as e:
        print(f"NL-to-SQL Utility: Error during prompt refinement LLM call: {e}")
        return f"Error refining prompt: {e}"

def generate_sql(refined_prompt: str, schema_info: str) -> str:
    """Generates a SQL query from a refined prompt."""
    print("NL-to-SQL Utility: Generate SQL...")
    # ... (Keep the rest of the generate_sql function as is)
    system_prompt = f"""You are an expert SQL query generator.
    Your task is to convert a refined natural language prompt into an accurate SQL query based on the provided database schema.
    Always generate a valid SQL query that starts with a SQL keyword like 'SELECT'.
    Do NOT include any conversational text, explanations, or backticks around the SQL query.
    Schema:
    {schema_info}
    """

    messages = [
        {"role": "system", "content": system_prompt.format(schema_info=schema_info)},
        {"role": "user", "content": f"Refined Prompt: {refined_prompt}"},
    ]

    try:
        response = ollama.chat(
            model=LLM_MODEL,
            messages=messages,
            options={"temperature": LLM_TEMP_SQL_GENERATION}
        )
        sql_query = response["message"]["content"].strip()
        return sql_query
    except Exception as e:
        print(f"NL-to-SQL Utility: Error during SQL generation LLM call: {e}")
        return "ERROR: Could not generate a valid SQL query."

def get_infra_details_via_nl_query(ip_address: str) -> Dict[str, Any]:
    """Orchestrates the NL-to-SQL process to get infra details."""
    print("NL-to-SQL Utility: Starting full process...")
    schema_info = get_db_schema()
    user_prompt = f"Get all infrastructure details for the host with IP address '{ip_address}'."

    refined_prompt = refine_prompt(user_prompt, schema_info)
    sql_query = generate_sql(refined_prompt, schema_info)

    if "ERROR" in sql_query:
        print(f"NL-to-SQL Utility: SQL generation failed. Returning empty dict.")
        return {}

    result = execute_query_lg(sql_query)

    if result.get("error"):
        print(f"NL-to-SQL Utility: Query failed: {result['error']}")
        return {}

    query_result = result.get("query_result")
    query_columns = result.get("query_columns")

    if not query_result or not query_columns:
        print("NL-to-SQL Utility: No data found.")
        return {}

    infra_details = {}
    if query_result and query_columns:
        row = query_result[0]
        infra_details = {query_columns[i]: row[i] for i in range(len(query_columns))}

        for key in ["os_details", "applications"]:
            if key in infra_details and isinstance(infra_details[key], str):
                try:
                    infra_details[key] = json.loads(infra_details[key])
                except json.JSONDecodeError:
                    print(f"Warning: Could not decode JSON for key '{key}'")

    return infra_details
