import uuid
from datetime import datetime

from sqlalchemy import (
    Column, String, Integer, Text, Enum, ForeignKey, DateTime,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base, relationship

from config import settings

engine = create_async_engine(settings.database_url, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
Base = declarative_base()


async def get_db():
    async with async_session() as session:
        yield session


# ── Models ──────────────────────────────────────────────


class Exam(Base):
    __tablename__ = "exams"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(255), nullable=False)
    duration_minutes = Column(Integer, nullable=False)
    paper_url = Column(Text, nullable=True)
    status = Column(Enum("draft", "published", "closed", name="exam_status"), default="draft")
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    questions = relationship("Question", back_populates="exam", cascade="all, delete-orphan")
    sessions = relationship("ExamSession", back_populates="exam")


class Question(Base):
    __tablename__ = "questions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    exam_id = Column(UUID(as_uuid=True), ForeignKey("exams.id", ondelete="CASCADE"), nullable=False)
    question_number = Column(Integer, nullable=False)
    body = Column(Text, nullable=False)
    max_marks = Column(Integer, default=0)
    type = Column(Enum("short", "long", "mcq", "descriptive", name="question_type"), default="descriptive")

    exam = relationship("Exam", back_populates="questions")
    answers = relationship("Answer", back_populates="question")

    __table_args__ = (UniqueConstraint("exam_id", "question_number"),)


class ExamSession(Base):
    __tablename__ = "exam_sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    exam_id = Column(UUID(as_uuid=True), ForeignKey("exams.id", ondelete="CASCADE"), nullable=False)
    student_name = Column(String(255), nullable=False)
    status = Column(Enum("in_progress", "submitted", "timed_out", name="session_status"), default="in_progress")
    current_question = Column(Integer, default=1)
    started_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    ended_at = Column(DateTime(timezone=True), nullable=True)

    exam = relationship("Exam", back_populates="sessions")
    answers = relationship("Answer", back_populates="session", cascade="all, delete-orphan")
    messages = relationship("ConversationMessage", back_populates="session", cascade="all, delete-orphan")


class Answer(Base):
    __tablename__ = "answers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("exam_sessions.id", ondelete="CASCADE"), nullable=False)
    question_id = Column(UUID(as_uuid=True), ForeignKey("questions.id", ondelete="CASCADE"), nullable=False)
    answer_text = Column(Text, nullable=False)
    answered_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    session = relationship("ExamSession", back_populates="answers")
    question = relationship("Question", back_populates="answers")

    __table_args__ = (UniqueConstraint("session_id", "question_id"),)


class ConversationMessage(Base):
    """Rolling LLM conversation history for the scribe."""
    __tablename__ = "conversation_messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("exam_sessions.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    session = relationship("ExamSession", back_populates="messages")
