# /home/genaidevassetv1/logesh/fieldOps/Fieldops/agents/general_llm_agent.py

import ollama
from typing import Dict, Any
from Fieldops.state_definitions import GraphState # Absolute import
from Fieldops.config import LLM_MODEL, LLM_TEMP_GENERAL # Absolute import

def general_llm_agent_node(state: GraphState) -> Dict[str, Any]:
    user_prompt = state["user_prompt"]
    sql_got_partial_info = state.get("sql_got_partial_info", False)
    sql_partial_response = state.get("sql_partial_response")
    query_result = state.get("query_result") # Raw query result, e.g., (('11101', 1), ('11102', 1))
    query_columns = state.get("query_columns") # Raw query columns, e.g., ['ZipCode', 'COUNT(`CustId`)']

    print(f"General LLM Agent: Processing prompt: '{user_prompt}'")
    state["agent"] = "general_llm"

    try:
        if sql_got_partial_info:
            # Prompt for cases where SQL Agent returned partial info (e.g., equipment inference)
            system_prompt = """You are a highly efficient AI assistant for a field service company.
            Your task is to provide concise, direct, and actionable information to the user.

            You have received relevant job details (Title, issue_type, Description) from the SQL Agent,
            but the user's original question is often about "equipment to carry" for a job, which is not directly available in the database.

            Your response should:
            1. Acknowledge that direct equipment lists are not in the database.
            2. **Infer and list potential equipment needed based *only* on the provided job 'Title' and 'Description' from the SQL raw data.**
               Use your general knowledge about common tools for such issues.
               Format this list using bullet points.
            3. Do NOT include conversational preambles, disclaimers about insufficient information, or suggestions to ask a supervisor or rephrase.
            4. Be professional and strictly focus on the inferred equipment list and the job details.

            Example (if job is 'WiFi Range Issue' - 'WiFi signal is weak in certain areas of the house'):
            While specific equipment lists are not directly in our database, based on the job details for 'WiFi Range Issue' (WiFi signal is weak in certain areas of the house), here are some types of equipment that might be useful:
            * WiFi signal analyzer/strength meter
            * Network cables (Ethernet)
            * Laptop for network configuration/diagnostics
            * Wireless access points or range extenders (for testing/replacement)
            * Basic hand tools (screwdriver set)

            If no relevant job details are found (i.e., SQL_RAW_DATA is empty or `query_result` is empty), simply state that no information was found for the job ID.
            """
            llm_user_message = f"User's original question: {user_prompt}"
            if sql_partial_response: # This is the formatted part from SQL agent
                llm_user_message += f"\n\nSQL_PARTIAL_INFO_FROM_SQL_AGENT:\n{sql_partial_response}"
            if query_result and query_columns: # This is the raw data
                raw_data_str = "SQL_RAW_DATA:\n"
                raw_data_str += "Columns: " + ", ".join(query_columns) + "\n"
                for row in query_result:
                    raw_data_str += str(row) + "\n"
                llm_user_message += f"\n{raw_data_str}"
            else:
                llm_user_message += "\nSQL_RAW_DATA: No specific job details found for this Job ID."

        else:
            # Prompt for general knowledge queries (no partial SQL info)
            system_prompt = """You are a helpful and knowledgeable AI assistant.
            Answer the user's question directly and concisely, using your general knowledge.
            Do NOT mention databases, tools, or limitations of your internal systems.
            If you do not know the answer, simply state that you don't have that information.
            """
            llm_user_message = user_prompt # Simply pass the original prompt

        messages = [{"role": "system", "content": system_prompt}]
        messages.append({"role": "user", "content": llm_user_message})

        response = ollama.chat(
            model=LLM_MODEL,
            messages=messages,
            options={"temperature": LLM_TEMP_GENERAL}
        )
        state["response"] = response["message"]["content"].strip()
        print(f"General LLM Agent: Response: {state['response']}")

    except Exception as e:
        error_message = f"General LLM Agent: Error during LLM call: {e}"
        print(error_message)
        state["response"] = f"I apologize, but I encountered an error while trying to answer your general question: {e}"
        state["agent"] = "system_error"
        if "suggestions" not in state or state["suggestions"] is None:
             state["suggestions"] = []
        state["suggestions"].append("An error occurred. Please try again later.")
    return state