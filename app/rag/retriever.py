from typing import List
from app.rag.vector_store import vector_store

def retrieve_context(query: str, top_k: int = 3) -> str:
    """
    Retrieves relevant context from the vector store and formats it as a string.
    """
    docs = vector_store.search(query, k=top_k)
    if not docs:
        return ""
    
    context_parts = [f"Source: {doc.metadata.get('source', 'Unknown')}\nContent: {doc.page_content}" for doc in docs]
    return "\n\n".join(context_parts)
