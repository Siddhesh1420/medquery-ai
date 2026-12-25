import json
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from rag import retrieve

questions = json.load(open("eval/questions.json", encoding="utf-8"))
checks = [q for q in questions if "must_contain" in q]

passed = 0
for q in checks:
    result = retrieve(q["question"], None)
    text = "".join(chunk.page_content for chunk, distance in result)
    ok = all(phrase in text for phrase in q["must_contain"])
    passed += ok
    print(q["id"], "PASS" if ok else "FAIL")

print(f"{passed}/{len(checks)} passed")