import json
from collections import defaultdict

types = {}
questions = json.load(open("eval/questions.json", encoding="utf-8"))
types={q["id"]: q["type"] for q in questions}

rows = []
for line in open("eval/ragas_scores.jsonl", encoding="utf-8"):
    r = json.loads(line)
    if "error" not in r:
        rows.append(r)

by_type = defaultdict(list)
for r in rows:
    by_type[types[r["id"]]].append(r)

for t, rs in by_type.items():
    f = sum(r["faithfulness"] for r in rs) / len(rs)
    c = sum(r["context_recall"] for r in rs) / len(rs)
    print(t, len(rs), round(f, 2), round(c, 2))