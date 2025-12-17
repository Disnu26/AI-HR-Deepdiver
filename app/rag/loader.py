import os
from typing import List
from langchain_community.document_loaders import PyPDFLoader, DirectoryLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

DATA_DIR = "./app/data"

def load_and_chunk_pdfs(chunk_size: int = 500, chunk_overlap: int = 50) -> List[Document]:
    """
    Loads PDFs from the data directory and splits them into chunks.
    """
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)
        return []

    loader = DirectoryLoader(DATA_DIR, glob="**/*.pdf", loader_cls=PyPDFLoader)
    documents = loader.load()

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", " ", ""]
    )
    
    chunks = text_splitter.split_documents(documents)
    print(f"Loaded {len(documents)} documents, split into {len(chunks)} chunks.")
    return chunks
