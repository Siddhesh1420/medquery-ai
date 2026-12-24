import json

REFUSAL = "I could not find this information in the uploaded documents."

def is_refusal(answer):
    return "could not find this information" in answer

rows = {}
for line in open("eval/results.jsonl", encoding="utf-8"):
    r = json.loads(line)
    rows[r["id"]] = r

for r in rows.values():
    if "error" in r:
        continue
    refused = is_refusal(r["answer"])
    wrong = (r["type"] == "refuse" and not refused) or (r["type"] != "refuse" and refused)
    if wrong:
        print(f'{r["id"]} [{r["type"]}] distance={r["best_distance"]}')
        print("  Q:", r["question"])
        print("  A:", r["answer"][:300].replace("\n", " "))
        print()