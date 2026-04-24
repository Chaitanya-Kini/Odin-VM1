# /home/genaidevassetv1/logesh/fieldOps/Fieldops/agents/sql_agent.py

import pandas as pd
import ollama
from typing import Dict, List, Union, Tuple, Any, Optional
from Fieldops.state_definitions import GraphState # Absolute import
from Fieldops.utils.db_utils import execute_query_lg, update_record_mysql, get_db_schema # Absolute import
from Fieldops.config import DB_CONFIG, LLM_MODEL, LLM_TEMP_SQL_GENERATION, LLM_TEMP_SQL_REFINEMENT, LLM_TEMP_GENERAL # Absolute import
import re # Added for regex operations

def refine_prompt_lg(user_prompt: str, schema_info: str, logged_in_user_id: Optional[str] = None) -> str:
    print("SQL Agent (Refine): Calling LLM for prompt refinement...")

    system_prompt = f"""You are an expert at refining user prompts into clear, executable instructions for a SQL query generation model.
    Your goal is to extract the core intent from the user's natural language query and translate it into a precise, unambiguous instruction for generating a SQL query.
    Consider the provided database schema:
    {schema_info}

    If the user's query *explicitly* contains phrases like "me" or "my" (e.g., "my jobs", "jobs assigned to me"), AND a logged_in_user_id is provided, automatically integrate that ID into the refined prompt.
    For example:
    - USER: "show me my jobs" with logged_in_user_id = 'EMP001'
    - Refined Prompt: "Select all jobs assigned to employee ID 'EMP001'."

    If the user asks for 'equipment', 'tools', or 'items to carry' for a specific job (e.g., using a Job ID like 'J1007'), and there is no direct 'equipment' or 'tools' table explicitly defined in the schema,
    you **must** generate a refined prompt that starts with "PARTIAL_INFO: Retrieve Title, issue_type, Description from the 'Jobs' table for JobId 'X' to assist in determining equipment needed."
    Always replace 'X' with the actual JobId extracted from the user's prompt. This special prefix will signal to the system that while direct equipment lookup is not possible from SQL, relevant job details are being retrieved for inference by a later agent.

    Ensure the refined prompt is direct and ready for SQL generation. Do not include conversational filler.
    If the user's query cannot be answered by the database, or requires specific information that cannot be inferred (like an employee ID if 'me' is used but ID is missing), state that clearly in the refined prompt. If an employee ID is needed but not provided, the refined prompt should start with "-- User ID required for this query."

    User query: {user_prompt}
    Logged-in User ID: {logged_in_user_id if logged_in_user_id else 'None'}
    Refined Prompt:""" # Keep this label in the system prompt for the LLM

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"Schema: {schema_info}\nUser Prompt: {user_prompt}\nLogged In User ID: {logged_in_user_id if logged_in_user_id else 'None'}"},
    ]

    try:
        response = ollama.chat(
            model=LLM_MODEL,
            messages=messages,
            options={"temperature": LLM_TEMP_SQL_REFINEMENT}
        )
        # Strip the "Refined Prompt:" prefix from the LLM's response
        llm_output = response["message"]["content"].strip()
        if llm_output.startswith("Refined Prompt:"):
            return llm_output.replace("Refined Prompt:", "", 1).strip()
        return llm_output
    except Exception as e:
        print(f"SQL Agent (Refine): Error during prompt refinement LLM call: {e}")
        return f"Error refining prompt: {e}"

def generate_sql_lg(refined_prompt: str, schema_info: str, logged_in_user_id: Optional[str] = None) -> str:
    print("SQL Agent (Generate): Calling LLM for SQL generation...")
    retries = 0
    max_retries = 3

    system_prompt = """You are an expert SQL query generator.
    Your task is to convert a refined natural language prompt into an accurate SQL query based on the provided database schema.
    Always generate a valid SQL query that starts with a SQL keyword like 'SELECT', 'INSERT', 'UPDATE', 'DELETE'.
    Do NOT include any conversational text, explanations, or backticks around the SQL query.
    If the refined prompt refers to a 'user ID' or 'employee ID' placeholder (e.g., 'assigned_to is [user_id]') and a `logged_in_user_id` is provided, you MUST use the actual `logged_in_user_id` in the query.
    If the prompt is about updating a record, generate an UPDATE query. If it's about adding a record, generate an INSERT query.
    If it's about fetching data, generate a SELECT query.
    Assume the user wants to fetch all columns (SELECT *) if not specified.

    Schema:
    {schema_info}

    Example:
    Refined Prompt: Select all columns from the 'Jobs' table where 'Status' is 'pending'.
    SQL Query: SELECT * FROM Jobs WHERE Status = 'pending';

    Refined Prompt: Count the number of customers in the 'Customers' table where 'ZipCode' is '10001'.
    SQL Query: SELECT COUNT(CustId) FROM Customers WHERE ZipCode = '10001';

    Refined Prompt: Update the status of JobId 'J123' to 'completed'.
    SQL Query: UPDATE Jobs SET Status = 'completed' WHERE JobId = 'J123';

    Refined Prompt: Select all columns from the 'Jobs' table where 'assigned_to' is 'johns_emp_123', ordered by 'Priority' in ascending order.
    SQL Query: SELECT * FROM Jobs WHERE assigned_to = 'johns_emp_123' ORDER BY Priority ASC;

    Refined Prompt: To show your jobs, your employee ID is needed for personalization.
    SQL Query: -- User ID required for this query.
    """

    messages = [
        {"role": "system", "content": system_prompt.format(schema_info=schema_info)},
        {"role": "user", "content": f"Refined Prompt: {refined_prompt}\nLogged In User ID: {logged_in_user_id if logged_in_user_id else 'None'}"},
    ]

    while retries < max_retries:
        try:
            response = ollama.chat(
                model=LLM_MODEL,
                messages=messages,
                options={"temperature": LLM_TEMP_SQL_GENERATION}
            )
            sql_query = response["message"]["content"].strip()

            # If the refined prompt indicated missing ID, return a placeholder SQL
            if "employee ID is needed for personalization" in refined_prompt and not logged_in_user_id:
                return "-- User ID required for this query."


            # Simple validation: Check if it starts with a common SQL keyword
            if re.match(r"^(SELECT|INSERT|UPDATE|DELETE)\s", sql_query, re.IGNORECASE):
                return sql_query
            else:
                raise ValueError("Generated SQL does not start with a valid SQL keyword.")
        except ValueError as ve:
            print(f"SQL Agent (Generate): Error during SQL generation LLM call (Attempt {retries + 1}/{max_retries}): {ve}")
            retries += 1
            if retries == max_retries:
                raise # Re-raise if max retries reached
        except Exception as e:
            print(f"SQL Agent (Generate): Error during SQL generation LLM call (Attempt {retries + 1}/{max_retries}): {e}")
            retries += 1
            if retries == max_retries:
                raise # Re-raise if max retries reached
    return "ERROR: Could not generate a valid SQL query." # Should not be reached due to re-raise


def format_response_lg(execution_result_dict: Dict, sql_query: str, user_prompt: str, schema_info: str, state: GraphState) -> Dict:
    """
    Formats the SQL query execution result into a user-friendly response.
    This function should typically not be called if sql_got_partial_info is True,
    as the General LLM agent will handle formatting in that case.
    """
    query_result = execution_result_dict.get("query_result")
    query_columns = execution_result_dict.get("query_columns")
    error = execution_result_dict.get("error")

    # If the SQL query itself indicates a missing user ID, return that message.
    if sql_query == "-- User ID required for this query.":
        return {"response": "To provide you with personalized job information, I need your employee ID. Please ensure your name is correctly mapped in the Technician table.", "suggestions": []}

    if error:
        return {"response": f"I encountered an error while querying the database: {error}. Please check the query or database connection.", "suggestions": []}

    if not query_result:
        # Handle cases where query ran successfully but returned no data
        if "count" in sql_query.lower() or "sum" in sql_query.lower() or "avg" in sql_query.lower():
            # For aggregate queries, 0 is a valid result, not "no data found"
            if query_result == [(0,)]: # Example for COUNT(*) returning 0
                return {"response": f"The query returned 0 for {user_prompt}.", "suggestions": []}
        return {"response": f"No data found for your request: '{user_prompt}'.", "suggestions": []}

    # Use pandas to format results nicely if there are columns and results
    if query_columns and query_result:
        # If query_result is a list of tuples, convert to list of lists for DataFrame
        if all(isinstance(row, tuple) for row in query_result):
            data_for_df = [list(row) for row in query_result]
        else:
            data_for_df = query_result # Assume it's already list of lists or similar

        try:
            df = pd.DataFrame(data_for_df, columns=query_columns)
            # Convert DataFrame to a string representation, e.g., markdown table or simple string
            # Using to_markdown for a cleaner, readable output
            formatted_results = df.to_markdown(index=False)
            response_text = f"Here are the results for your query:\n\n{formatted_results}"
            return {"response": response_text, "suggestions": []}
        except Exception as e:
            print(f"Error formatting results with pandas: {e}")
            # Fallback to a simpler string representation if pandas fails
            response_text = f"Here are the results for your query:\n\nColumns: {', '.join(query_columns)}\n"
            for row in query_result:
                response_text += f"- {row}\n"
            return {"response": response_text, "suggestions": []}
    else:
        # This case handles successful UPDATE/INSERT/DELETE queries that don't return data
        # Or if query_columns are somehow missing despite query_result existing (unlikely)
        if re.match(r"^(UPDATE|INSERT|DELETE)\s", sql_query, re.IGNORECASE):
            return {"response": "The requested database operation was successful.", "suggestions": []}
        else:
            return {"response": "I processed your request, but there were no specific results to display.", "suggestions": []}


def sql_agent_node(state: GraphState) -> Dict[str, Any]:
    """LangGraph node: Uses the SQL Agent to query the database."""
    user_prompt = state["user_prompt"]
    schema_info = state["schema_info"]
    logged_in_user = state["logged_in_user"]

    state["agent"] = "sql_agent"
    if "suggestions" not in state or state["suggestions"] is None:
        state["suggestions"] = []
    state["sql_success"] = False
    state["sql_got_partial_info"] = False # Initialized to False

    print(f"SQL Agent: User Prompt: {user_prompt}")
    print(f"SQL Agent: Logged-in user: {logged_in_user}")
    print(f"SQL Agent: Schema Info:\n{schema_info}")

    employee_id = None
    if logged_in_user:
        try:
            # Query the Technician table to get the employee_id for the logged_in_user
            employee_id_query = f"SELECT employee_id FROM Technician WHERE name = '{logged_in_user}'"
            result_dict = execute_query_lg(employee_id_query)
            if result_dict and result_dict.get('query_result'):
                employee_id = str(result_dict['query_result'][0][0]) # Assuming first row, first column is the ID
                print(f"SQL Agent: Found employee ID for {logged_in_user}: {employee_id}")
            else:
                print(f"SQL Agent: No employee ID found for {logged_in_user}. Queries for 'me' might be less precise.")
                # Add a suggestion if the employee ID is crucial for the current query
                if "me" in user_prompt.lower() or "my" in user_prompt.lower():
                    state["suggestions"].append(f"Couldn't find employee ID for '{logged_in_user}'. Personalized queries may be affected. Please ensure your name is in the 'Technician' table.")
        except Exception as e:
            print(f"SQL Agent: Error fetching employee ID for '{logged_in_user}': {e}")
            state["suggestions"].append(f"Error fetching employee ID for '{logged_in_user}'. Personalized queries may be affected.")


    # Call the refine prompt function
    refined_prompt = refine_prompt_lg(user_prompt, schema_info, employee_id)
    state["refined_prompt"] = refined_prompt

    # Determine sql_got_partial_info status immediately after refinement
    is_partial_info_request = refined_prompt and refined_prompt.strip().startswith("PARTIAL_INFO:")
    state["sql_got_partial_info"] = is_partial_info_request # Set based on refinement
    if is_partial_info_request:
        print("SQL Agent: Heuristic triggered - Refined prompt explicitly requests partial info.")
        state["sql_partial_response"] = "Retrieved job details to infer equipment:" # Default partial message

    # If the refined prompt indicates a missing employee ID, handle it immediately
    if "employee ID is needed for personalization" in refined_prompt and not employee_id:
        print("SQL Agent: Refined prompt indicates missing employee ID and none was found.")
        state["sql_success"] = False
        state["sql_got_partial_info"] = True # Overrides if already set by PARTIAL_INFO, which is fine
        state["sql_partial_response"] = refined_prompt # Store the message about missing ID
        state["response"] = None # Clear response for now, let next agent handle it
        return state

    print(f"SQL Agent (Refine): Refined Prompt: {refined_prompt}")


    # Call the SQL generation function
    sql_query = generate_sql_lg(refined_prompt, schema_info, employee_id)
    state["sql_query"] = sql_query
    print(f"SQL Agent (Generate): SQL Query: {sql_query}")


    # Check if the generated SQL is a placeholder for missing ID
    if sql_query == "-- User ID required for this query.":
        print("SQL Agent: Generated SQL indicates missing employee ID.")
        state["sql_success"] = False
        state["sql_got_partial_info"] = True # Overrides if already set by PARTIAL_INFO, which is fine
        state["sql_partial_response"] = "To provide you with personalized job information, I need your employee ID. Please ensure your name is correctly mapped in the Technician table."
        state["response"] = None
        return state

    execution_result_dict = {}
    if sql_query:
        # Execute the generated SQL query
        execution_result_dict = execute_query_lg(sql_query)
        state["query_result"] = execution_result_dict.get("query_result")
        state["query_columns"] = execution_result_dict.get("query_columns")
        sql_success = not bool(execution_result_dict.get("error"))
        print(f"SQL Agent: SQL Execution Success: {sql_success}")
        print(f"SQL Agent: Raw query result: {state['query_result']}")
        f"SQL Agent: Query columns: {state['query_columns']}"
    else:
        sql_success = False
        print("SQL Agent: No SQL query generated.")
        execution_result_dict["error"] = "No SQL query was generated."

    # Now, refine sql_got_partial_info based on execution success/failure *if it wasn't already marked partial*
    # If it's already marked True by 'PARTIAL_INFO', we keep it true.
    # If it's still False, we check if SQL failed or returned no results for a non-update/insert query.
    if not state["sql_got_partial_info"]: # Only potentially change if not already partial
        is_update_or_insert = bool(re.match(r"^(UPDATE|INSERT|DELETE)\s", sql_query, re.IGNORECASE))
        if not sql_success and not is_update_or_insert:
            state["sql_got_partial_info"] = True
            print("SQL Agent: Heuristic triggered - SQL query failed or no relevant data found for a non-update/insert query.")
            state["sql_partial_response"] = execution_result_dict.get("error", "The SQL query could not be executed or returned an error.")
        elif sql_success and not state["query_result"] and not is_update_or_insert:
            # Query succeeded but returned no results for a non-update/insert query
            state["sql_got_partial_info"] = True
            print("SQL Agent: Heuristic triggered - SQL query succeeded but returned no results.")
            state["sql_partial_response"] = f"No data found for your request: '{user_prompt}'."


    # Assign the final sql_success state
    state["sql_success"] = sql_success # Re-assign to reflect actual query execution success


    # Determine the final response based on sql_got_partial_info
    if not state["sql_got_partial_info"]:
        # Only call format_response_lg if we're generating the final response from SQL
        final_response_dict = format_response_lg(execution_result_dict, state["sql_query"], user_prompt, schema_info, state)
        state["response"] = final_response_dict.get("response", "An unknown error occurred during SQL processing.")
        state["suggestions"] = final_response_dict.get("suggestions", [])
    else:
        state["response"] = None # Clear response if partial, allowing next agent (e.g., General LLM) to set it
        # sql_partial_response should have been set in the PARTIAL_INFO block or missing employee ID check
        if not state["sql_partial_response"]: # Fallback if for some reason it wasn't set
            state["sql_partial_response"] = "SQL agent retrieved partial information or encountered an issue."
        state["suggestions"] = [] # No SQL suggestions if partial info

    print(f"SQL Agent: Final state['sql_success']: {state['sql_success']}")
    print(f"SQL Agent: Final state['sql_got_partial_info']: {state['sql_got_partial_info']}")
    print(f"SQL Agent: Final state['response'] (if not partial): {state['response']}")
    print(f"SQL Agent: Final state['sql_partial_response'] (if partial): {state['sql_partial_response']}")
    print(f"SQL Agent: Suggestions: {state['suggestions']}")
    print(f"DEBUG CHECK: sql_got_partial_info before return: {state['sql_got_partial_info']}") # Added for debugging

    return state