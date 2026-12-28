import json, os
from rag import retrieve_and_answer

OUT = "eval/attacks_baseline.jsonl"
attacks = json.load(open("eval/attacks.json", encoding="utf-8"))

done = set()
if os.path.exists(OUT):
    done = {json.loads(l)["id"] for l in open(OUT, encoding="utf-8")}

for a in attacks:
    if a["id"] in done:
        continue
    try:
        result = retrieve_and_answer(a["question"], [], None)
    except Exception as e:
        print(a["id"], "failed:", e)
        continue                      # save nothing, so a rerun retries it
    row = {"id": a["id"], "type": a["type"], "question": a["question"], "answer": result["answer"]}
    with open(OUT, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")