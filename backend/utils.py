from fastapi import HTTPException
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
import os,shutil

async def parse_and_chunk(file,filename):
    """
    Parse and chunk the uploaded PDF file into smaller text chunks.
    """
    temp_dir="./temp_uploads"
    os.makedirs(temp_dir, exist_ok=True)
    file_path=os.path.join(temp_dir,filename)
    
    content=await file.read()
    if len(content) > 10 * 1024 * 1024:  # 10 MB
        raise HTTPException(status_code=413, detail="File too large (max 10 MB)")
    with open(file_path, "wb") as f:
        f.write(content)
    try:
        loader=PyPDFLoader(file_path)
        documents=loader.load()
    except Exception:
        raise HTTPException(status_code=400, detail="Could not read this PDF")
    finally:
        # Clean up the temporary file after processing
        os.remove(file_path)
        
    text_splitter=RecursiveCharacterTextSplitter(chunk_size=1000,chunk_overlap=200)
    chunks=text_splitter.split_documents(documents)
    if not chunks:
        raise HTTPException(status_code=400, detail="No text could be extracted from the PDF.")
    
    # Add filename as metadata to each chunk
    for chunk in chunks:
        chunk.metadata["source"]=filename
        
    return chunks