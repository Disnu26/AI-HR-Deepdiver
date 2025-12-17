from pydantic import BaseModel
from typing import Optional, List

class InterviewCreate(BaseModel):
    candidate_name: str
    domain: str

class InterviewResponse(BaseModel):
    id: int
    candidate_name: str
    status: str
    current_question: Optional[str] = None
    topic: Optional[str] = None

class AnswerRequest(BaseModel):
    interview_id: int
    answer: str

class AnswerResponse(BaseModel):
    status: str  # continue, next_topic, completed
    next_question: Optional[str] = None
    message: Optional[str] = None

class StatusResponse(BaseModel):
    id: int
    status: str
    completed_topics: List[str]
    current_topic: Optional[str]

class InterviewResultResponse(BaseModel):
    interview_id: int
    total_questions: int
    total_score: float
    result: str
    feedback: str
