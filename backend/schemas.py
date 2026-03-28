from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


# ── Exams ───────────────────────────────────────────────

class ExamCreate(BaseModel):
    title: str
    duration_minutes: int


class ExamOut(BaseModel):
    id: UUID
    title: str
    duration_minutes: int
    paper_url: str | None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


# ── Questions ───────────────────────────────────────────

class QuestionOut(BaseModel):
    id: UUID
    exam_id: UUID
    question_number: int
    body: str
    max_marks: int
    type: str

    class Config:
        from_attributes = True


# ── Sessions ────────────────────────────────────────────

class SessionStart(BaseModel):
    exam_id: UUID
    student_name: str


class SessionState(BaseModel):
    session_id: UUID
    current_question: int
    total_questions: int
    questions: list[QuestionOut]
    answers: dict[str, str]


# ── Scribe ──────────────────────────────────────────────

class ScribeRequest(BaseModel):
    session_id: UUID
    utterance: str


class ScribeResponse(BaseModel):
    intent: str
    response_text: str
    current_question: int | None = None
    answer_saved: bool = False
