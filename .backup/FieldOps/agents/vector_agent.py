from typing import Dict, Any
from Fieldops.state_definitions import GraphState # Absolute import
# Correct import path for your LlamaIndexManager (assuming it's in Fieldops/llm/)
from llm.LlamaIndexManager import clsLlamaIndexManager as LlamaIndexManager # Corrected path


def vector_agent_node(state: GraphState) -> Dict[str, Any]:
    """LangGraph node: Uses the VectorDB Agent (LlamaIndex) to query the knowledge base."""
    user_prompt = state["user_prompt"]
    project_name = state["project_name"]
    print(f"Vector Agent: User Prompt: {user_prompt}, Project: {project_name}")
    state["agent"] = "vector_agent"
    state["vector_response"] = ""
    state["vector_found_relevant_context"] = False
    if "suggestions" not in state or state["suggestions"] is None:
         state["suggestions"] = []

    instance = LlamaIndexManager.get_instance() # Get the singleton instance
    print("Project name is :", project_name)
    query_engine = instance.getChatEngine(project_name) # Use the chat engine from LlamaIndexManager

    if query_engine is None:
        print(f"Vector Agent: Query engine is None for project '{project_name}'.")
        # CORRECTED LINE BELOW: Completed the f-string literal
        state["response"] = f"No knowledge base available for project '{project_name}'. If you are a developer, please ensure the vector store is correctly initialized and accessible for this project."
        state["vector_response"] = state["response"]
        state["vector_found_relevant_context"] = False
        return state

    try:
        response = query_engine.chat(user_prompt) # Execute the vector query
        response_text = str(response)
        print(f"Vector Agent: Raw Response: {response_text}")

        # Check if the response included source nodes.
        # This checks the 'source_nodes' attribute of the LlamaIndex response object.
        relevant_context_found = bool(getattr(response, 'source_nodes', []))
        # CORRECTED LINE BELOW: Completed the f-string literal
        print(f"Vector Agent: Relevant context found: {relevant_context_found} (Source nodes count: {len(getattr(response, 'source_nodes', []))})")

        state["response"] = response_text
        state["vector_response"] = response_text
        state["vector_found_relevant_context"] = relevant_context_found
        
        # Add a default suggestion if no relevant context was found
        if not relevant_context_found:
            # CORRECTED LINE BELOW: Completed the f-string literal
            state["suggestions"].append("Try rephrasing your question or ask about a different topic. The knowledge base might not have information on this specific query.")

        print("Vector Agent: Finished query.")
        return state

    except Exception as e:
        # CORRECTED LINE BELOW: Completed the f-string literal
        error_message = f"Vector Agent: Error during knowledge base query: {e}. Please ensure the vector database is running and accessible."
        print(error_message)
        state["response"] = error_message
        state["vector_response"] = error_message
        state["vector_found_relevant_context"] = False
        state["agent"] = "system_error" # Indicate a system error
        state["suggestions"].append("An error occurred with the knowledge base. Please try again later.")
        return state