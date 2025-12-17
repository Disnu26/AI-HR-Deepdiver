
import asyncio
import sys
import os

sys.path.append(os.getcwd())

from sqlalchemy import text
from app.database import AsyncSessionLocal

async def migrate():
    async with AsyncSessionLocal() as session:
        print("Migrating: Adding deep_dives_performed column...")
        try:
            await session.execute(text("ALTER TABLE interviews ADD COLUMN deep_dives_performed INTEGER DEFAULT 0"))
            await session.commit()
            print("Migration successful.")
        except Exception as e:
            print(f"Migration failed (might already exist): {e}")

if __name__ == "__main__":
    if os.name == 'nt':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(migrate())
