import asyncio
import json
import os
import sys

from dotenv import load_dotenv
from openai import AsyncOpenAI
from ragas.llms import llm_factory
from ragas.metrics.collections import ContextRecall, Faithfulness

load_dotenv("backend/.env")          # run this script from the repo root

RESULTS = "backend/eval/results_baseline.jsonl"
OUT = "backend/eval/ragas_scores.jsonl"
LIMIT = int(sys.argv[1]) if len(sys.argv) > 1 else None

IDS = ["ng-01", "dia-01", "hyp-01",                      # the first three are the sanity check
       "dia-03", "dia-08", "hyp-06", "hyp-07", "lab-01", "lab-06",
       "lab-02", "lab-04", "lab-08",
       "x-01", "x-02", "x-03",
       "ng-02", "ng-03", "dia-11", "hyp-11","hyp-02","x-04"]

client = AsyncOpenAI(
    api_key=os.environ["GROQ_API_KEY"],
    base_url="https://api.groq.com/openai/v1",                  # Groq's OpenAI-compatible address
    max_retries=5,
)
llm = llm_factory("openai/gpt-oss-20b", provider="openai", client=client, max_tokens=4096)
faithfulness = Faithfulness(llm=llm)
context_recall = ContextRecall(llm=llm)


async def main():
    rows = {}
    for line in open(RESULTS, encoding="utf-8"):
        r = json.loads(line)
        rows[r["id"]] = r                      # the last row per question wins

    done = set()
    if os.path.exists(OUT):
        done = {json.loads(l)["id"] for l in open(OUT, encoding="utf-8")
                if "error" not in json.loads(l)}

    ids = IDS[:LIMIT] if LIMIT else IDS
    for qid in ids:
        if qid in done:
            continue
        r = rows[qid]
        # the disclaimer is added by our code, not by the model, so leave it out of the scoring
        answer = r["answer"].split("⚠️")[0].strip()
        try:
            f = await faithfulness.ascore(
                user_input=r["question"], response=answer,
                retrieved_contexts=r["contexts"])
            c = await context_recall.ascore(
                user_input=r["question"], retrieved_contexts=r["contexts"],
                reference=r["ground_truth"])
            row = {"id": qid, "type": r["type"],
                   "faithfulness": f.value, "context_recall": c.value}
        except Exception as e:
            row = {"id": qid, "error": str(e)[:200]}

        with open(OUT, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\n")
        print(row)
        await asyncio.sleep(3)


asyncio.run(main())