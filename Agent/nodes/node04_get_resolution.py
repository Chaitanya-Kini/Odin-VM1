from Agent.state_definitions import GraphState
from Agent.utils.llm_utils import query_llm_for_resolution

def get_resolution_node(state: GraphState):
    """
    This node queries the LLM to get a resolution based on the prompt and the log index.

    It takes the 'index' and 'prompt' from the state, creates a query engine,
    and returns the LLM's response as the 'resolution'.
    """

    # Retrieve the index and prompt from the state
    index = state.get("index")
    prompt = state.get("prompt")

    if not index or not prompt:
        print("Error: Index or prompt not found in state. Cannot query LLM.")
        return {"resolution": "Failed to generate a resolution due to missing data."}

    # Call the new utility function to get the resolution
    resolution = query_llm_for_resolution(index, prompt)

    # Return a dictionary to update the state with the final resolution
    return {"resolution": resolution}
