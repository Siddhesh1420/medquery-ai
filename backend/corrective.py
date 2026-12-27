from typing import Optional, TypedDict
from rag import retrieve_scored,rewrite_queries,rrf_merge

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

def merge_pairs(pair_lists, n):
    """Merge several lists of (chunk, distance) pairs into the best n, using RRF for the order."""
    dist = {}
    for pairs in pair_lists:
        for doc, d in pairs:
            key = doc.page_content
            dist[key] = min(d,dist.get(key,d))
    merged = rrf_merge([[doc for doc, _ in pairs] for pairs in pair_lists])
    return [(doc, dist[doc.page_content]) for doc in merged[:n]]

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