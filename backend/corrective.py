from typing import Optional, TypedDict
import re,os
from langchain_core.documents import Document
from langgraph.graph import StateGraph, END
from rag import retrieve_scored, rewrite_queries, rrf_merge, answer_from, get_reranker

HIGH = 0.0      # best score at or above this: context is "correct"
LOW = -5.0      # best score below this: "incorrect"; in between: "ambiguous"
KEEP = 6            # keep at most this many strips per chunk
FLOOR = -8.0        # strips scoring below this are dropped, unless it is the best strip

class State(TypedDict):
    question: str
    chat_history: list
    selected_doc: Optional[str]
    result: list                    # (chunk, distance) pairs
    top_score: Optional[float]      # best reranker score
    response: dict

def refine_chunk(question, doc):
    """Keep only the strips of the chunk that are relevant to the question."""
    lines = doc.page_content.split("\n")
    short = sum(1 for l in lines if len(l.strip()) < 15)
    if short / len(lines) > 0.4:      # mostly tiny lines = a table, not sentences
        return doc
    strips = [s for s in re.split(r"(?<=[.!?])\s+|\n", doc.page_content) if len(s) >= 15]
    if len(strips) <= 1:
        return doc
    scores = get_reranker().predict([[question, s] for s in strips])
    ranked = sorted(range(len(strips)), key=lambda i: -scores[i])
    keep_idx = [i for i in ranked[:KEEP] if scores[i] >= FLOOR] or ranked[:1]
    kept = [strips[i] for i in sorted(keep_idx)]        # sorted: back in the original order
    return Document(page_content=" ".join(kept), metadata=doc.metadata)

def refine_pairs(question, pairs):
    """Refine every chunk in a list of (chunk, distance) pairs."""
    return [(refine_chunk(question, doc), dist) for doc, dist in pairs]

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
    
def generate_node(state):
    # TODO 1: call answer_from with the question, the chat history and state["result"],
    #         and return it as {"response": <the answer>}
    answer = answer_from(state["question"], state["chat_history"], state["result"])
    return {"response": answer}

def refine_node(state):
    if os.getenv("REFINE", "1") == "0":   # REFINE=0 switches refinement off, for comparing runs
        return {}
    return {"result": refine_pairs(state["question"], state["result"])}

graph = StateGraph(State)
graph.add_node("retrieve", retrieve_node)
graph.add_node("rewrite_ambiguous", rewrite_ambiguous_node)
graph.add_node("rewrite_incorrect", rewrite_incorrect_node)
graph.add_node("generate", generate_node)
graph.add_node("refine",refine_node)
graph.set_entry_point("retrieve")
graph.add_conditional_edges("retrieve", route, {
    "correct": "generate",
    "ambiguous": "rewrite_ambiguous",
    "incorrect": "rewrite_incorrect"
})
graph.add_edge("rewrite_ambiguous", "generate")
graph.add_edge("rewrite_incorrect", "generate")
graph.add_edge("rewrite_ambiguous", "refine")
graph.add_edge("rewrite_incorrect", "refine")
graph.add_edge("refine", "generate")
graph.add_edge("generate", END)
app = graph.compile()

def corrective_answer(question, chat_history, selected_doc=None):
    final = app.invoke({"question": question, "chat_history": chat_history,
                        "selected_doc": selected_doc, "result": [],
                        "top_score": None, "response": {}})
    return final["response"]