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

def search_rewritten(question, selected_doc):
    """Retrieve once for each rewritten query. Returns (list of pair lists, best reranker score)."""
    pair_lists, best = [], None
    for q in rewrite_queries(question):
        pairs, top = retrieve_scored(q, selected_doc)
        pair_lists.append(pairs)
        if top is not None and (best is None or top > best):
            best = top
    return pair_lists, best

def rewrite_incorrect_node(state):
    """Incorrect context: drop the first chunks and use only the rewritten searches."""
    lists, best = search_rewritten(state["question"], state["selected_doc"])
    n = 4 if state["selected_doc"] else 8
    return {"result": merge_pairs(lists, n), "top_score": best}

def rewrite_ambiguous_node(state):
    """Ambiguous context: keep the first chunks and add the rewritten searches."""
    lists, best = search_rewritten(state["question"], state["selected_doc"])
    n = 4 if state["selected_doc"] else 8
    scores = [s for s in (state["top_score"], best) if s is not None]
    return {"result": merge_pairs([state["result"]] + lists, n),
            "top_score": max(scores) if scores else None}
    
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