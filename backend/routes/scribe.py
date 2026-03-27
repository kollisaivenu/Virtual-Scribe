from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db, ExamSession, Question, Answer, ConversationMessage
from schemas import ScribeRequest, ScribeResponse
from services.scribe_service import process_utterance
from config import settings

router = APIRouter(prefix="/scribe", tags=["scribe"])


@router.post("/", response_model=ScribeResponse)
async def talk_to_scribe(
    body: ScribeRequest,
    db: AsyncSession = Depends(get_db),
):
    """Process a student's spoken utterance through the AI scribe."""
    result = await db.execute(
        select(ExamSession).where(
            ExamSession.id == body.session_id,
            ExamSession.status == "in_progress",
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="No active session found")

    current_q = session.current_question

    count_result = await db.execute(
        select(func.count()).select_from(Question).where(Question.exam_id == session.exam_id)
    )
    total_q = count_result.scalar()

    # Get questions
    q_result = await db.execute(
        select(Question)
        .where(Question.exam_id == session.exam_id)
        .order_by(Question.question_number)
    )
    questions = [
        {
            "id": str(q.id),
            "question_number": q.question_number,
            "body": q.body,
            "max_marks": q.max_marks,
            "type": q.type,
        }
        for q in q_result.scalars().all()
    ]

    # Get conversation history
    msg_result = await db.execute(
        select(ConversationMessage)
        .where(ConversationMessage.session_id == body.session_id)
        .order_by(ConversationMessage.created_at)
    )
    all_messages = msg_result.scalars().all()
    recent = all_messages[-settings.max_llm_context_messages:]
    conversation = [{"role": m.role, "content": m.content} for m in recent]

    # Process through AI scribe
    result = await process_utterance(
        utterance=body.utterance,
        questions=questions,
        conversation_history=conversation,
        current_question=current_q,
    )

    intent = result.get("intent", "clarify")
    response_text = result.get("response_text", "")
    navigate_to = result.get("navigate_to")
    is_answer = result.get("is_answer", False)

    # Handle navigation
    if intent == "navigate" and navigate_to:
        nav_q = int(navigate_to)
        if 1 <= nav_q <= total_q:
            session.current_question = nav_q
            current_q = nav_q
        else:
            response_text = f"Question {nav_q} doesn't exist. The exam has {total_q} questions."

    # Handle answer recording
    answer_saved = False
    if is_answer:
        answer_text = response_text
        if answer_text.upper().startswith("ANSWER: "):
            answer_text = answer_text[8:]

        current_question_data = next(
            (q for q in questions if q["question_number"] == current_q), None
        )
        if current_question_data:
            q_id = current_question_data["id"]
            existing = await db.execute(
                select(Answer).where(
                    Answer.session_id == body.session_id,
                    Answer.question_id == q_id,
                )
            )
            existing_answer = existing.scalar_one_or_none()

            if existing_answer:
                existing_answer.answer_text = answer_text
            else:
                db.add(Answer(
                    session_id=body.session_id,
                    question_id=q_id,
                    answer_text=answer_text,
                ))

            answer_saved = True
            response_text = f"I've recorded your answer for question {current_q}."

    # Save conversation messages
    db.add(ConversationMessage(
        session_id=body.session_id, role="user", content=body.utterance
    ))
    db.add(ConversationMessage(
        session_id=body.session_id, role="assistant", content=response_text
    ))

    await db.commit()

    return ScribeResponse(
        intent=intent,
        response_text=response_text,
        current_question=current_q,
        answer_saved=answer_saved,
    )
