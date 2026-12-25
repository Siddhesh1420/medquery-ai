import json
import os
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

DOCS = "eval/docs"
FILES = ["sde-diabetes-fs.pdf", "STEPS_Hypertension_Fact_Sheet.pdf"]
OUT = "eval/fixtures/chunks.json"

splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)

rows = []
for name in FILES:
    pages = PyPDFLoader(os.path.join(DOCS, name)).load()
    chunks = splitter.split_documents(pages)
    for chunk in chunks:
        rows.append({"text": chunk.page_content, "source": name})

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(rows, f, ensure_ascii=False, indent=1)
print(len(rows), "chunks written")