from app.rag.vector_store import vector_store
from sklearn.metrics.pairwise import cosine_similarity

def calculate_similarity(answer: str, expected_concept: str) -> float:
    """
    Calculates cosine similarity between candidate answer and expected concept.
    Uses the embedding model from the vector store to save memory.
    """
    if not answer or not expected_concept:
        return 0.0
    
    # Ensure model is loaded
    if vector_store.embedding_model is None:
         # Fallback if vector store hasn't initialized successfully (though it should have)
         from sentence_transformers import SentenceTransformer
         from app.config import settings
         model = SentenceTransformer(settings.EMBEDDING_MODEL)
    else:
        model = vector_store.embedding_model

    embeddings = model.encode([answer, expected_concept])
    score = cosine_similarity([embeddings[0]], [embeddings[1]])[0][0]
    return float(score)
