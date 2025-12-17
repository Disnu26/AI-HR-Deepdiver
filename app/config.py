from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "AI Recruiter Interview Engine"
    DATABASE_URL: str = "postgresql+asyncpg://postgres:password@localhost/ai_recruiter"
    
    # User provided Ollama configuration
    OLLAMA_BASE_URL: str = "http://10.100.20.76:11434"
    OLLAMA_MODEL: str = "phi4:14b-fp16"
    
    # RAG Configuration
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    VECTOR_DB_PATH: str = "faiss_index"

    class Config:
        env_file = ".env"

settings = Settings()
