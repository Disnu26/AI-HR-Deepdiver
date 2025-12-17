import asyncio
import sys
import os

sys.path.append(os.getcwd())

from sqlalchemy import text
from app.database import AsyncSessionLocal

async def verify():
    async with AsyncSessionLocal() as session:
        result = await session.execute(text("SELECT id, topic, expected_concept FROM questions"))
        rows = result.fetchall()
        for row in rows:
            print(f"ID: {row.id}, Topic: {row.topic}")
            print(f"Concept: {row.expected_concept[:50]}..." if row.expected_concept else "Concept: None")
            print("-" * 20)

if __name__ == "__main__":
    if os.name == 'nt':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(verify())
