from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
import random
from sqlalchemy import select, distinct, func
from app.database import get_db
from app.models import Interview, Question, Answer, InterviewMemory, InterviewResult
from app.schemas import InterviewCreate, InterviewResponse, AnswerRequest, AnswerResponse, StatusResponse, InterviewResultResponse
from app.interview_engine.engine import engine

router = APIRouter()

@router.post("/start", response_model=InterviewResponse)
async def start_interview(request: InterviewCreate, db: AsyncSession = Depends(get_db)):
    # Create interview
    new_interview = Interview(candidate_name=request.candidate_name, domain=request.domain, questions_asked_count=1)
    db.add(new_interview)
    await db.commit()
    await db.refresh(new_interview)
    
    # Get RANDOM first question for the DOMAIN
    # Using func.random() might vary by DB, but here we can fetch IDs and pick one python-side for simplicity/portability
    q_res = await db.execute(select(Question.id).where(Question.domain == request.domain))
    all_q_ids = q_res.scalars().all()
    
    if not all_q_ids:
        q_text = "No questions found for this domain."
        topic = "Unknown"
    else:
        chosen_id = random.choice(all_q_ids)
        q_res = await db.execute(select(Question).where(Question.id == chosen_id))
        question = q_res.scalars().first()
        q_text = question.base_question
        topic = question.topic

    # Save initial question text to last_question
    new_interview.last_question = q_text
    new_interview.current_topic = topic
    await db.commit()

    return InterviewResponse(
        id=new_interview.id,
        candidate_name=new_interview.candidate_name,
        status="active",
        current_question=q_text,
        topic=topic
    )

@router.post("/answer", response_model=AnswerResponse)
async def submit_answer(request: AnswerRequest, db: AsyncSession = Depends(get_db)):
    # Fetch interview state
    result = await db.execute(select(Interview).where(Interview.id == request.interview_id))
    interview = result.scalars().first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
        
    # Determine Topics Order for this Domain dynamically
    # Helper to get topics for this domain in order
    # Assuming order by ID is sufficient for 'flow'
    q_res = await db.execute(select(Question).where(Question.domain == interview.domain).order_by(Question.id.asc()))
    questions = q_res.scalars().all()
    # Extract unique topics in order of appearance
    domain_topics = []
    seen = set()
    for q in questions:
        if q.topic not in seen:
            domain_topics.append(q.topic)
            seen.add(q.topic)
            
    if not domain_topics:
         return AnswerResponse(status="completed", message="No topics found for domain.")

    # Re-query memories to see what's done
    mem_res = await db.execute(select(InterviewMemory).where(InterviewMemory.interview_id == interview.id))
    memories = mem_res.scalars().all()
    completed_topics = [m.topic for m in memories]
    
    # Current topic logic
    # If we have current_topic in DB (from previous step), use it. 
    # But wait, we didn't add the column yet? 
    # Ah, I see I did NOT add the column to the model in previous steps, 
    # I only PLANNED to add it but then implemented the `expected_concept` instead.
    # The previous `interview.py` code I saw used `interview.current_topic` but fail-safed to calculating it.
    # checking `models.py` again (from memory or recent view), `Interview` model has:
    # `current_topic = Column(String, nullable=True)`
    # `current_depth = Column(Integer, default=0)`
    # So the columns EXIST. Excellent.
    
    current_topic = interview.current_topic
    current_depth = interview.current_depth
    
    print(f"DEBUG RT: submit_answer - ID={interview.id}, Topic={current_topic}, Depth={current_depth}")

    if not current_topic:
        # Should be initialized, but if not:
        current_topic = next((t for t in domain_topics if t not in completed_topics), None)
        current_depth = 0
        if not current_topic:
             return AnswerResponse(status="completed", message="Already Completed")

    # Get the LAST question asked to pass to engine.
    # We rely on `last_question` column
    last_question_text = interview.last_question
    if not last_question_text:
         # Fallback
         q_row = next((q for q in questions if q.topic == current_topic), None)
         last_question_text = q_row.base_question if q_row else "Start"

    # Engine Processing
    print(f"DEBUG RT: calling engine with depth={current_depth} deep_dives_performed={interview.deep_dives_performed}")
    result = await engine.process_answer(
        db, 
        interview.id, 
        last_question_text, 
        request.answer, 
        current_depth, 
        current_topic,
        deep_dives_performed=interview.deep_dives_performed
    )
    
    # Update Interview State
    print(f"DEBUG RT: engine returned status={result['status']} depth={result['depth']}")
    
    # Check if a NEW deep dive started
    if current_depth == 0 and result["depth"] > 0:
        print(f"DEBUG RT: New Deep Dive Started. Incrementing count.")
        interview.deep_dives_performed += 1

    interview.current_depth = result["depth"]
    
    if result["status"] == "next_topic":
        print(f"DEBUG RT: Status is next_topic, changing topic...")
        
        # 1. Increment Question Count (Main Questions)
        interview.questions_asked_count += 1
        
        # 2. Check Limit (Max 5)
        MAX_QUESTIONS = 5
        if interview.questions_asked_count > MAX_QUESTIONS:
            # End Interview
            print("DEBUG RT: Max questions reached. Ending interview.")
            interview.status = "completed"
            interview.last_question = None
            
            # --- GENERATE RESULT LOGIC ---
            # Calculate Scores
            # Fetch all answers
            ans_res = await db.execute(select(Answer).where(Answer.interview_id == interview.id))
            all_answers = ans_res.scalars().all()
            
            if all_answers:
                total_s = sum(a.similarity_score for a in all_answers) / len(all_answers)
            else:
                total_s = 0.0
            
            interview.total_score = total_s
            interview.result = "Pass" if total_s >= 0.7 else "Fail"
            
            # Create Result Record
            result_record = InterviewResult(
                interview_id=interview.id,
                total_questions=len(all_answers), # Total interactions including deep dives
                total_score=total_s,
                result=interview.result,
                feedback=f"Completed {interview.questions_asked_count-1} main topics. Final Score: {total_s:.2f}"
            )
            db.add(result_record)
            await db.commit()
            
            return AnswerResponse(status="completed", message=f"Interview Completed. Result: {interview.result} (Score: {total_s:.2f})")

        # 3. Select Random Next Question
        # Filter out "completed" QUESTIONS (topics)
        # We need to find topics that are NOT in `completed_topics`
        # OR better: exclude questions we strictly asked as main questions?
        # The prompt says "select random next question... filtering out asked questions".
        # We track `completed_topics` via Memory.
        # But let's just use `completed_topics` list we already have.
        
        # Fetch all question IDs for domain
        q_res = await db.execute(select(Question).where(Question.domain == interview.domain))
        domain_qs = q_res.scalars().all()
        
        # Filter
        available_qs = [q for q in domain_qs if q.topic not in completed_topics and q.topic != current_topic]
        
        if not available_qs:
             # No more unique topics
             # Perform result generation (Duplicate logic, ideally refactor to helper)
             interview.status = "completed"
             interview.last_question = None
             
             # Calculate Scores
             ans_res = await db.execute(select(Answer).where(Answer.interview_id == interview.id))
             all_answers = ans_res.scalars().all()
             
             if all_answers:
                 total_s = sum(a.similarity_score for a in all_answers) / len(all_answers)
             else:
                 total_s = 0.0
             
             interview.total_score = total_s
             interview.result = "Pass" if total_s >= 0.7 else "Fail"
             
             # Create Result Record
             result_record = InterviewResult(
                 interview_id=interview.id,
                 total_questions=len(all_answers),
                 total_score=total_s,
                 result=interview.result,
                 feedback=f"Completed {interview.questions_asked_count} main topics (No more available). Final Score: {total_s:.2f}"
             )
             db.add(result_record)
             await db.commit()

             return AnswerResponse(
                status="completed", 
                message=f"No more topics available. Result: {interview.result} (Score: {total_s:.2f})"
             )
             
        # Pick Random
        next_q_obj = random.choice(available_qs)
        next_t = next_q_obj.topic
        next_q = next_q_obj.base_question
        
        interview.current_topic = next_t
        interview.current_depth = 0
        interview.last_question = next_q
        
        await db.commit()

        return AnswerResponse(
            status="continue",
            next_question=next_q,
            message=f"Moving to next topic: {next_t}"
        )
    
    else:
        # Continue same topic
        print(f"DEBUG RT: Status continue, saving depth {interview.current_depth}")
        interview.last_question = result["next_question"]
        await db.commit()
        
        return AnswerResponse(
            status="continue",
            next_question=result["next_question"]
        )

@router.get("/status/{id}", response_model=StatusResponse)
async def get_status(id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Interview).where(Interview.id == id))
    interview = result.scalars().first()
    if not interview:
        raise HTTPException(status_code=404, detail="Not found")
        
    mem_res = await db.execute(select(InterviewMemory).where(InterviewMemory.interview_id == id))
    memories = mem_res.scalars().all()
    completed = [m.topic for m in memories]
    
    return StatusResponse(
        id=interview.id,
        status=interview.status,
        completed_topics=completed,
        current_topic=interview.current_topic
    )

@router.get("/result/{id}", response_model=InterviewResultResponse)
async def get_result(id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(InterviewResult).where(InterviewResult.interview_id == id))
    int_result = result.scalars().first()
    
    if not int_result:
        raise HTTPException(status_code=404, detail="Result not found (Interview might be incomplete)")
        
    return InterviewResultResponse(
        interview_id=int_result.interview_id,
        total_questions=int_result.total_questions,
        total_score=int_result.total_score,
        result=int_result.result,
        feedback=int_result.feedback
    )
