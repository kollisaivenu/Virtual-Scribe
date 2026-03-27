from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db, Exam, ExamSession, Question, Answer
from schemas import SessionStart, SessionState, QuestionOut

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post("/start", response_model=SessionState)
async def start_session(body: SessionStart, db: AsyncSession = Depends(get_db)):
    """Start an exam session. Anyone with the exam ID can start."""
    result = await db.execute(select(Exam).where(Exam.id == body.exam_id))
    exam = result.scalar_one_or_none()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    if exam.status != "published":
        raise HTTPException(status_code=400, detail="Exam is not available")

    # Get questions
    q_result = await db.execute(
        select(Question).where(Question.exam_id == body.exam_id).order_by(Question.question_number)
    )
    questions = q_result.scalars().all()
    if not questions:
        raise HTTPException(status_code=400, detail="Exam has no questions")

    # Always create a new session
    session = ExamSession(
        exam_id=body.exam_id,
        student_name=body.student_name,
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)

    return SessionState(
        session_id=session.id,
        current_question=session.current_question,
        total_questions=len(questions),
        questions=[QuestionOut.model_validate(q) for q in questions],
        answers={},
    )


@router.post("/{session_id}/submit")
async def submit_session(session_id: UUID, db: AsyncSession = Depends(get_db)):
    """Submit an exam."""
    result = await db.execute(
        select(ExamSession).where(ExamSession.id == session_id)
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    if session.status != "in_progress":
        raise HTTPException(status_code=400, detail="Session already ended")

    answer_result = await db.execute(
        select(Answer).where(Answer.session_id == session_id)
    )
    answer_count = len(answer_result.scalars().all())

    session.status = "submitted"
    session.ended_at = datetime.utcnow()
    await db.commit()

    return {"message": "Exam submitted", "answers_saved": answer_count}


@router.get("/{session_id}/results")
async def get_results(session_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get submitted answers for a session."""
    result = await db.execute(select(ExamSession).where(ExamSession.id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    answer_result = await db.execute(
        select(Answer, Question)
        .join(Question, Answer.question_id == Question.id)
        .where(Answer.session_id == session_id)
        .order_by(Question.question_number)
    )

    results = []
    for answer, question in answer_result.all():
        results.append({
            "question_number": question.question_number,
            "question_body": question.body,
            "max_marks": question.max_marks,
            "answer_text": answer.answer_text,
            "answered_at": answer.answered_at,
        })

    return {
        "session_id": session_id,
        "student_name": session.student_name,
        "status": session.status,
        "answers": results,
    }
