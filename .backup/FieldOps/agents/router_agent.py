# /home/genaidevassetv1/logesh/fieldOps/Fieldops/agents/router_agent.py

import ollama
from typing import Dict, Any
from Fieldops.state_definitions import GraphState # Absolute import
from Fieldops.config import LLM_MODEL, LLM_TEMP_ROUTER # Absolute import

def router_agent_node(state: GraphState) -> Dict[str, Any]:
    """
    LangGraph node: Acts as the intelligent router.
    Uses an LLM to classify the user's intent and decide which agent to call next.
    """
    user_prompt = state["user_prompt"]
    print(f"Router Agent: Analyzing user prompt: '{user_prompt}'")
    state["agent"] = "router_agent" # Set agent state immediately

    try:
        # --- MODIFIED SYSTEM PROMPT BELOW ---
        system_prompt = """You are an intelligent routing assistant for a field service application. Your task is to analyze the user's
        query and determine which specialized agent is best suited to answer it.

        Respond with ONLY one of the following tags:
        - 'SQL_AGENT': If the query clearly requests structured data from a database (e.g., "list jobs", "what is the status of job 123", "who is assigned to this customer", "show me pending tasks", "count all devices", "find customers whose phone number starts with X"). Look for keywords related to fetching or manipulating specific data records, or direct questions about data points.
        - 'VECTOR_AGENT': If the query asks for information from a knowledge base, documentation, or unstructured text (e.g., "how to troubleshoot the XYZ device", "what are the common issues with model X device?", "explain the new service policy"). Look for keywords related to explanations, procedures, or general knowledge.
        - 'GENERAL_LLM': If the query is a general question, a greeting, a personal introduction (like "tell me about yourself" or "who are you"), a philosophical question, or anything that doesn't fit neatly into structured database queries or a knowledge base lookup. This is the default fallback for general conversation.

        Examples:
        USER: what are the details of job J1001
        ASSISTANT: SQL_AGENT

        USER: who is assigned to customer John Doe
        ASSISTANT: SQL_AGENT

        USER: What are the common issues with model X device?
        ASSISTANT: VECTOR_AGENT

        USER: How do I reset the password for a field technician?
        ASSISTANT: VECTOR_AGENT

        USER: Hello
        ASSISTANT: GENERAL_LLM

        USER: give an intro about urself
        ASSISTANT: GENERAL_LLM

        USER: How tall is the Eiffel Tower?
        ASSISTANT: GENERAL_LLM
        """
        # --- END MODIFIED SYSTEM PROMPT ---
        response = ollama.chat(
            model=LLM_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            options={"temperature": LLM_TEMP_ROUTER}
        )
        decision_tag = response["message"]["content"].strip().upper()

        if decision_tag in ["SQL_AGENT", "VECTOR_AGENT", "GENERAL_LLM"]:
            state["next_agent_to_call"] = decision_tag
            print(f"Router Agent: LLM decided to route to: {decision_tag}")
        else:
            print(f"Router Agent: LLM returned unexpected tag '{decision_tag}'. Defaulting to GENERAL_LLM.")
            state["next_agent_to_call"] = "GENERAL_LLM"
            state["response"] = "I'm having trouble understanding your request's specific intent. Let me try a general answer."
            state["agent"] = "system"

    except Exception as e:
        error_message = f"Router Agent: Error during routing decision: {e}. Defaulting to GENERAL_LLM."
        print(error_message)
        state["next_agent_to_call"] = "GENERAL_LLM"
        state["response"] = f"I apologize, but I encountered an error while trying to understand your request: {e}"
        state["agent"] = "system_error"
        if "suggestions" not in state or state["suggestions"] is None:
             state["suggestions"] = []
        state["suggestions"].append("An error occurred during routing. Please try again.")
    return state