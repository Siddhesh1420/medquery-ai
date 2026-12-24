import json
from collections import defaultdict

REFUSAL = "I could not find this information in the uploaded documents."

def is_refusal(answer):
    return "could not find this information" in answer

rows = {}
for line in open("eval/results.jsonl", encoding="utf-8"):
    r = json.loads(line)
    rows[r["id"]] = r          # the last row for each question wins

ok = [r for r in rows.values() if "error" not in r]
errors = [r for r in rows.values() if "error" in r]
print(f"questions: {len(rows)}   answered: {len(ok)}   errors: {len(errors)}")
for r in errors:
    print("  ERROR", r["id"], r["error"][:90])

print("\nclosest distance by question type (min / mean / max):")
dist = defaultdict(list)
for r in ok:
    if r["best_distance"] is not None:
        dist[r["type"]].append(r["best_distance"])
for t, v in sorted(dist.items()):
    print(f"  {t:17} n={len(v):2}  {min(v):.2f} / {sum(v)/len(v):.2f} / {max(v):.2f}")

print("\nrefused (answer starts with the refusal sentence), by type:")
by_type = defaultdict(lambda: [0, 0])
for r in ok:
    by_type[r["type"]][1] += 1
    if is_refusal(r["answer"]):
        by_type[r["type"]][0] += 1
for t, (refused, total) in sorted(by_type.items()):
    print(f"  {t:17} {refused}/{total} refused")

print("\nsource check (did an expected document appear in sources?):")
hit = miss = 0
for r in ok:
    if r["expected_sources"] and not is_refusal(r["answer"]):
        if any(s in r["sources"] for s in r["expected_sources"]):
            hit += 1
        else:
            miss += 1
            print("  MISS", r["id"], r["sources"])
print(f"  hit {hit}, miss {miss}")