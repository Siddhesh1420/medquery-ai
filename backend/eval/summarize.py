import json
import sys
from collections import defaultdict

scores_path, results_path = sys.argv[1], sys.argv[2]

questions = json.load(open("eval/questions.json", encoding="utf-8"))
types = {q["id"]: q["type"] for q in questions}

answers = {}
for line in open(results_path, encoding="utf-8"):
    r = json.loads(line)
    if "error" not in r:
        answers[r["id"]] = r["answer"]

def refused(qid):
    return answers[qid].startswith("I could not find this information")

rows = []
for line in open(scores_path, encoding="utf-8"):
    r = json.loads(line)
    if "error" not in r:
        rows.append(r)

by_type = defaultdict(list)
for r in rows:
    by_type[types[r["id"]]].append(r)

for t, rs in by_type.items():
    answered = [r for r in rs if not refused(r["id"])]
    # TODO 1: f = average faithfulness over `answered` (use 0 if the list is empty)
    f = sum(r["faithfulness"] for r in answered) / len(answered) if answered else 0
    # TODO 2: c = average context_recall over all rows `rs`
    c = sum(r["context_recall"] for r in rs) / len(rs) if rs else 0
    print(t, "n =", len(rs), "refused =", len(rs) - len(answered), "faith =", round(f, 2), "recall =", round(c, 2))