from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db, Exam, Question
from schemas import ExamCreate, ExamOut, QuestionOut
from services.pdf_parser import extract_text_from_pdf, parse_questions_with_llm
from services.storage import upload_file

router = APIRouter(prefix="/exams", tags=["exams"])


@router.post("/", response_model=ExamOut)
async def create_exam(body: ExamCreate, db: AsyncSession = Depends(get_db)):
    exam = Exam(title=body.title, duration_minutes=body.duration_minutes)
    db.add(exam)
    await db.commit()
    await db.refresh(exam)
    return exam


@router.get("/{exam_id}", response_model=ExamOut)
async def get_exam(exam_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Exam).where(Exam.id == exam_id))
    exam = result.scalar_one_or_none()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    return exam


@router.post("/{exam_id}/upload-paper")
async def upload_paper(
    exam_id: UUID,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Upload a PDF question paper and parse it into structured questions using LLM."""
    result = await db.execute(select(Exam).where(Exam.id == exam_id))
    exam = result.scalar_one_or_none()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")

    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    file_bytes = await file.read()

    paper_text = await extract_text_from_pdf(file_bytes)
    if not paper_text.strip():
        raise HTTPException(status_code=400, detail="Could not extract text from PDF")

    try:
        parsed = await parse_questions_with_llm(paper_text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to parse questions: {str(e)}")

    # Delete existing questions for this exam
    existing = await db.execute(select(Question).where(Question.exam_id == exam_id))
    for q in existing.scalars().all():
        await db.delete(q)

    # Insert parsed questions
    for q_data in parsed:
        question = Question(
            exam_id=exam_id,
            question_number=q_data["question_number"],
            body=q_data["body"],
            max_marks=q_data.get("max_marks", 0),
            type=q_data.get("type", "descriptive"),
        )
        db.add(question)

    # Upload PDF to S3/MinIO
    s3_key = f"papers/{exam_id}/{file.filename}"
    upload_file(file_bytes, s3_key, content_type="application/pdf")
    exam.paper_url = s3_key

    # Auto-publish once questions are parsed
    exam.status = "published"
    await db.commit()

    return {"message": f"Parsed {len(parsed)} questions", "questions": parsed, "exam_id": str(exam_id)}


@router.get("/{exam_id}/questions", response_model=list[QuestionOut])
async def get_questions(exam_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Question).where(Question.exam_id == exam_id).order_by(Question.question_number)
    )
    return result.scalars().all()
