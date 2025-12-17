import asyncio
import sys
import os

sys.path.append(os.getcwd())

from sqlalchemy import text
from app.database import AsyncSessionLocal

async def migrate():
    async with AsyncSessionLocal() as session:
        print("Starting V2 Migration...")
        
        # 1. Add columns to 'interviews' table
        print("Adding columns to 'interviews'...")
        try:
            await session.execute(text("ALTER TABLE interviews ADD COLUMN questions_asked_count INTEGER DEFAULT 0"))
            print("- Added 'questions_asked_count'")
        except Exception as e:
            print(f"- 'questions_asked_count' might already exist: {e}")
            await session.rollback()

        try:
            await session.execute(text("ALTER TABLE interviews ADD COLUMN total_score FLOAT"))
            print("- Added 'total_score'")
        except Exception as e:
            # Postgres doesn't error on ADD COLUMN IF NOT EXISTS easily in one line without check, catching exception is safer for ad-hoc
            print(f"- 'total_score' might already exist: {e}")
            await session.rollback()

        try:
            await session.execute(text("ALTER TABLE interviews ADD COLUMN result VARCHAR"))
            print("- Added 'result'")
        except Exception as e:
            print(f"- 'result' might already exist: {e}")
            await session.rollback()

        # 2. Create 'interview_results' table
        print("Creating 'interview_results' table...")
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS interview_results (
            id SERIAL PRIMARY KEY,
            interview_id INTEGER UNIQUE NOT NULL,
            total_questions INTEGER,
            total_score FLOAT,
            result VARCHAR,
            feedback TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT fk_interview
                FOREIGN KEY(interview_id) 
                REFERENCES interviews(id)
        );
        """
        try:
            await session.execute(text(create_table_sql))
            print("- Table 'interview_results' created (or existed).")
        except Exception as e:
            print(f"Error creating table: {e}")
            await session.rollback()
            return

        await session.commit()
        print("Migration V2 Complete.")

if __name__ == "__main__":
    if os.name == 'nt':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(migrate())
