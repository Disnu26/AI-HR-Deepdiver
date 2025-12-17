import os
import faiss
import pickle
from typing import List, Tuple
from langchain_core.documents import Document
from sentence_transformers import SentenceTransformer
from app.config import settings
from app.rag.loader import load_and_chunk_pdfs

class VectorStore:
    def __init__(self):
        self.embedding_model = SentenceTransformer(settings.EMBEDDING_MODEL)
        self.index = None
        self.documents = []  # Metadata store usually, here we keep simple list corresponding to index
        self.index_path = settings.VECTOR_DB_PATH

    def build_index(self):
        """
        Loads documents, creates embeddings, and builds FAISS index.
        """
        chunks = load_and_chunk_pdfs()
        if not chunks:
            print("No documents found in data directory.")
            return

        texts = [doc.page_content for doc in chunks]
        self.documents = chunks
        
        print("Generating embeddings...")
        embeddings = self.embedding_model.encode(texts, convert_to_numpy=True)
        
        dimension = embeddings.shape[1]
        self.index = faiss.IndexFlatL2(dimension)
        self.index.add(embeddings)
        
        print(f"Index built with {self.index.ntotal} vectors.")
        self.save_index()

    def save_index(self):
        if self.index:
            faiss.write_index(self.index, f"{self.index_path}.index")
            with open(f"{self.index_path}.pkl", "wb") as f:
                pickle.dump(self.documents, f)
            print("Index saved to disk.")

    def load_index(self):
        if os.path.exists(f"{self.index_path}.index") and os.path.exists(f"{self.index_path}.pkl"):
            self.index = faiss.read_index(f"{self.index_path}.index")
            with open(f"{self.index_path}.pkl", "rb") as f:
                self.documents = pickle.load(f)
            print("Index loaded from disk.")
        else:
            print("Index not found, building new one...")
            self.build_index()

    def search(self, query: str, k: int = 3) -> List[Document]:
        if not self.index:
            self.load_index()
        
        if not self.index or self.index.ntotal == 0:
            return []

        query_vector = self.embedding_model.encode([query], convert_to_numpy=True)
        distances, indices = self.index.search(query_vector, k)
        
        results = []
        for i, idx in enumerate(indices[0]):
            if idx != -1 and idx < len(self.documents):
                results.append(self.documents[idx])
        
        return results

# Singleton instance
vector_store = VectorStore()
