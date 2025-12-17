from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models import Answer, Question, Interview
# from app.rag.retriever import retrieve_context # Removed per requirement
from app.slm.ollama_client import generate_response
from app.slm.prompts import build_followup_prompt, build_evaluation_prompt
from app.interview_engine.similarity import calculate_similarity
from app.interview_engine.depth_controller import DepthController
from app.interview_engine.memory import save_memory

class InterviewEngine:
    def __init__(self):
        self.depth_controller = DepthController()

    async def process_answer(self, db: AsyncSession, interview_id: int, question_text: str, answer_text: str, current_depth: int, topic: str, deep_dives_performed: int = 0):
        # 1. Calculate Score
        score = 0.0
        
        if current_depth == 0:
            # Main Question: Use Cosine Similarity with Expected Concept
            result = await db.execute(select(Question).where(Question.topic == topic))
            question = result.scalars().first()
            expected_concept = question.expected_concept if question and question.expected_concept else ""
            score = calculate_similarity(answer_text, expected_concept)
        else:
            # Deep Dive Question: Use LLM Evaluation
            eval_prompt = build_evaluation_prompt(question_text, answer_text)
            score_str = await generate_response(eval_prompt)
            try:
                # Simple extraction: look for float
                import re
                match = re.search(r"(\d+(\.\d+)?)", score_str)
                if match:
                    score = float(match.group(1))
                    # Clamp to 0-1 just in case
                    score = max(0.0, min(1.0, score))
            except Exception as e:
                print(f"Error parsing LLM score: {e}")
                score = 0.5 # Default fallback
        
        # 4. Save Answer
        db_answer = Answer(
            interview_id=interview_id,
            question_text=question_text,
            candidate_answer=answer_text,
            depth_level=current_depth,
            similarity_score=score
        )
        db.add(db_answer)
        await db.commit()

        # 5. Determine Next Step
        action = self.depth_controller.determine_next_step(current_depth, score)
        
        # NEW: Check Max Deep Dives Limit
        # If action is 'deepen' (meaning we are at depth 0 and want to go deeper),
        # but we have already done 2 or more deep dive chains, we force 'next_topic'.
        if action == "deepen" and current_depth == 0 and deep_dives_performed >= 2:
            print(f"DEBUG Engine: Deep dive blocked by limit ({deep_dives_performed} >= 2). Moving to next topic.")
            action = "next_topic"

        next_question = ""
        next_depth = current_depth
        status = "continue"

        if action == "deepen":
            # Generate follow-up using SLM
            # Context is removed/empty as per requirements
            prompt = build_followup_prompt("", answer_text)
            next_question = await generate_response(prompt)
            next_depth += 1
        else:
            # Move to next topic (handled by caller/route usually getting next Q from DB)
            # For engine perspective, we return specific signal
            status = "next_topic"
            # Summarize this topic
            await save_memory(db, interview_id, topic, score, f"Finished topic {topic} at depth {current_depth}")

        return {
            "status": status,
            "next_question": next_question,
            "depth": next_depth,
            "score": score
        }

engine = InterviewEngine()
