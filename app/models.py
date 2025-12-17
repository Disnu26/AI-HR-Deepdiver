from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class Interview(Base):
    __tablename__ = "interviews"

    id = Column(Integer, primary_key=True, index=True)
    candidate_name = Column(String, index=True)
    domain = Column(String)
    status = Column(String, default="active")  # active, completed
    current_topic = Column(String, nullable=True)
    current_depth = Column(Integer, default=0)
    last_question = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # V2 Scoring Fields
    questions_asked_count = Column(Integer, default=0) # Main questions only
    deep_dives_performed = Column(Integer, default=0) # Track deep dives chains initiated
    total_score = Column(Float, nullable=True)
    result = Column(String, nullable=True) # Pass/Fail

    answers = relationship("Answer", back_populates="interview")
    memories = relationship("InterviewMemory", back_populates="interview")
    interview_result = relationship("InterviewResult", back_populates="interview", uselist=False)

class InterviewResult(Base):
    __tablename__ = "interview_results"

    id = Column(Integer, primary_key=True, index=True)
    interview_id = Column(Integer, ForeignKey("interviews.id"), unique=True)
    total_questions = Column(Integer)
    total_score = Column(Float)
    result = Column(String) # Pass/Fail
    feedback = Column(Text) # JSON report
    created_at = Column(DateTime, default=datetime.utcnow)

    interview = relationship("Interview", back_populates="interview_result")

class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    domain = Column(String, index=True)
    topic = Column(String)
    base_question = Column(Text)
    expected_concept = Column(Text, nullable=True)

class Answer(Base):
    __tablename__ = "answers"

    id = Column(Integer, primary_key=True, index=True)
    interview_id = Column(Integer, ForeignKey("interviews.id"))
    question_text = Column(Text)
    candidate_answer = Column(Text)
    depth_level = Column(Integer, default=0)
    similarity_score = Column(Float, default=0.0)

    interview = relationship("Interview", back_populates="answers")

class InterviewMemory(Base):
    __tablename__ = "interview_memory"

    id = Column(Integer, primary_key=True, index=True)
    interview_id = Column(Integer, ForeignKey("interviews.id"))
    topic = Column(String)
    understanding_level = Column(String) # low, medium, high
    notes = Column(Text)

    interview = relationship("Interview", back_populates="memories")
