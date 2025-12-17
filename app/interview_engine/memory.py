from sqlalchemy.ext.asyncio import AsyncSession
from app.models import InterviewMemory, Interview

async def save_memory(db: AsyncSession, interview_id: int, topic: str, score: float, notes: str):
    """
    Saves a summarized memory of the interview segment.
    """
    # Simple rule-based understanding level
    if score > 0.75:
        level = "high"
    elif score > 0.5:
        level = "medium"
    else:
        level = "low"

    memory_entry = InterviewMemory(
        interview_id=interview_id,
        topic=topic,
        understanding_level=level,
        notes=notes
    )
    db.add(memory_entry)
    await db.commit()
    await db.refresh(memory_entry)
