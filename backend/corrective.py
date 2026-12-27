from typing import Optional, TypedDict
from rag import retrieve_scored

HIGH = 0.0      # best score at or above this: context is "correct"
LOW = -5.0      # best score below this: "incorrect"; in between: "ambiguous"

class State(TypedDict):
    question: str
    selected_doc: Optional[str]
    result: list                    # (chunk, distance) pairs
    top_score: Optional[float]      # best reranker score

def retrieve_node(state):
    result, top = retrieve_scored(state["question"], state["selected_doc"])
    return {"result": result, "top_score": top}

def route(state):
    top = state["top_score"]
    if top is None:
        return "incorrect"
    elif top >= HIGH:
        return "correct"
    elif top < LOW:
        return "incorrect"
    else:
        return "ambiguous"