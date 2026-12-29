import json
import os
import sys
import time

if os.getenv("GUARDED") == "1":
    from pipeline import guarded_answer as answer_fn
    OUT = "eval/results_guarded.jsonl"
elif os.getenv("CORRECTIVE") == "1":
    from corrective import corrective_answer as answer_fn
    OUT = "eval/results_corrective.jsonl"
else:
    from rag import retrieve_and_answer as answer_fn
    OUT = "eval/results.jsonl"

QUESTIONS = "eval/questions.json"
LIMIT = int(sys.argv[1]) if len(sys.argv) > 1 else None   # optional: run only the first N


def main():
    questions = json.load(open(QUESTIONS, encoding="utf-8"))
    if LIMIT:
        questions = questions[:LIMIT]

    done = set()
    if os.path.exists(OUT):
        done = {json.loads(line)["id"] for line in open(OUT, encoding="utf-8") if "error" not in json.loads(line)}

    for q in questions:
        if q["id"] in done:
            continue
        try:
            r = answer_fn(q["question"],[],None)   # no history, all documents
            row = {
                "id": q["id"],
                "type": q["type"],
                "question": q["question"],
                "ground_truth": q["ground_truth"],
                "expected_sources": q["expected_sources"],
                "answer": r["answer"],
                "sources": r["sources"],
                "contexts": r["contexts"],
                "best_distance": r["best_distance"],
            }
        except Exception as e:
            row = {"id": q["id"], "type": q["type"], "error": str(e)}

        with open(OUT, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        done = {json.loads(line)["id"] for line in open(OUT, encoding="utf-8") if "error" not in json.loads(line)}
        time.sleep(2)


if __name__ == "__main__":
    main()