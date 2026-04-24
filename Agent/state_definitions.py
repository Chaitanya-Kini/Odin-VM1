from typing_extensions import TypedDict
from llama_index.core import VectorStoreIndex
from typing import List, Optional

# Define the overall graph state with corrected types
class GraphState(TypedDict):
    alarm_info: dict
    infra_details: Optional[dict]
    relevant_log_paths: List[str]
    logs_info: dict
    index: VectorStoreIndex
    prompt: str
    resolution: str
