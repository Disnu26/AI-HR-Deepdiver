from fastapi import FastAPI
from app.routes import interview
from app.database import engine, Base, AsyncSessionLocal
from app.models import Question
from app.rag.vector_store import vector_store
from sqlalchemy import select
from app.config import settings
import asyncio

app = FastAPI(title=settings.PROJECT_NAME)

app.include_router(interview.router, prefix="/interview", tags=["Interview"])

@app.on_event("startup")
async def startup_event():
    # 1. Initialize DB Tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # 2. Seed Questions if empty
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Question))
        if not result.scalars().first():
            print("Seeding default questions...")
            seed_data = [
                Question(domain="Engineering", topic="Basic Concepts", base_question="Explain the difference between a process and a thread."),
                Question(domain="Engineering", topic="Advanced Algorithms", base_question="How would you implement an LRU Cache efficiently?"),
                Question(domain="Engineering", topic="System Design", base_question="Design a URL shortening service like bit.ly.")
            ]
            db.add_all(seed_data)
            await db.commit()
            print("Seeding complete.")
    
    # 3. Initialize Vector Store (build index)
    # This might take time, good to run in background or blocking if needed for readiness
    # For now, blocking.
    print("Initializing Vector Store...")
    vector_store.load_index() # Will build if not exists

@app.on_event("shutdown")
async def shutdown_event():
    await engine.dispose()
