import os
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import FastAPI,UploadFile, File, HTTPException , Request
from fastapi.middleware.cors import CORSMiddleware
from schemas import UploadResponse, QuestionInput, AnswerResponse, SummaryRequest, SummaryResponse
from utils import parse_and_chunk
from rag import embed_and_store, retrieve_and_answer , summarize_document , delete_document,vector_store

app = FastAPI(
    title="Medquery-AI",
    description="A medical assistant that multiple files from user and answer their question",
    version="1.0.0",
    debug=False,
)
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173","http://65.0.97.255"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

documents=[]
history=[]

@app.get("/")
async def root():
    return {"message": "MedQuery API is running"}

@app.post("/upload")
@limiter.limit("5/minute")
async def upload_documents(request: Request, files: list[UploadFile]=File(...)):
    responses=[]
    for file in files:
        safe_name = os.path.basename(file.filename or "")
        if not safe_name.lower().endswith(".pdf"):
            raise HTTPException(status_code=400, detail="Only PDF files are allowed")
        chunks=await parse_and_chunk(file, safe_name)
        # Removes older uploads
        existing = vector_store.get(where={"source": safe_name})
        if existing["ids"]:
            vector_store.delete(where={"source": safe_name})
        n_chunks=embed_and_store(chunks,safe_name)
        # Removes older uploads from the documents list
        documents[:] = [d for d in documents if d["filename"] != safe_name]
        documents.append({"filename":safe_name,"chunks":n_chunks})
        response=UploadResponse(filename=safe_name, chunks_stored=n_chunks)
        responses.append(response)
    return responses
        
    
@app.post("/ask")
@limiter.limit("10/minute")
async def question_answer(request: Request, input: QuestionInput):
    result=retrieve_and_answer(input.question,input.chat_history,input.selected_doc)
    history.append({"question":input.question,"answer":result["answer"],"avg_score":result["avg_score"]})
    response=AnswerResponse(answer=result["answer"],sources=result["sources"],avg_score=result["avg_score"])
    return response
    
@app.post("/summarize")
@limiter.limit("5/minute")
async def summarize(request: Request, input: SummaryRequest):
    summary=summarize_document(input.doc_id)
    response=SummaryResponse(summary=summary["summary"])
    return response

@app.get("/documents")
def get_docs():
    metas = vector_store.get()["metadatas"]
    counts = {}
    for m in metas:
        name = m["source"]
        counts[name] = counts.get(name, 0) + 1
    return [{"filename": name, "chunks": n} for name, n in counts.items()]

@app.get("/history")
def get_history():
    return history[-20:]

@app.delete("/documents/{doc_id}")
def delete_documents(doc_id:str):
    delete_document(doc_id)
    global documents
    documents=[doc for doc in documents if doc['filename']!=doc_id]
    return {"message":f"Document {doc_id} deleted successfully."}

# Checks if server is working
@app.get("/health")
def get_health():
    return {"status":"ok"}
