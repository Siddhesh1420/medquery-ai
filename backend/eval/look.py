import json
import sys

wanted = sys.argv[1]
for line in open("eval/results.jsonl", encoding="utf-8"):
    r = json.loads(line)
    if "error" in r:
        continue
    if r["id"] == wanted:
        print("Q:", r["question"])
        print("sources:", r["sources"])
        for i, c in enumerate(r["contexts"]):
            print(f"\n--- chunk {i} ({len(c)} chars)")
            print(c[:350].replace("\n", " "))
        print("\nContains '160'?", any("160" in c for c in r["contexts"]))