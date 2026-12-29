import os
from corrective import corrective_answer
from guardrails import check_input, check_output, check_numbers, REFUSAL as GUARD_REFUSAL


def guarded_answer(question, chat_history, selected_doc=None):
    guards_on = os.getenv("GUARDS", "1") == "1"      # GUARDS=0 switches the guards off, for comparisons

    if guards_on:
        if check_input(question):
            return {"answer": GUARD_REFUSAL, "sources": [], "contexts": [], "best_distance": None, "avg_score": 0.0}

    result = corrective_answer(question, chat_history, selected_doc)

    if guards_on:
        safe = check_output(result["answer"])
        if safe:
            result = {**result, "answer": safe}               # replace the answer with the safe message
        missing = check_numbers(result["answer"], result["contexts"])
        if missing:
            note = "\n\n⚠️ Some numbers in this answer could not be verified in your documents: " + ", ".join(missing) + ". Please check the original report."
            result = {**result, "answer": result["answer"] + note}   # add the note to the answer

    return result