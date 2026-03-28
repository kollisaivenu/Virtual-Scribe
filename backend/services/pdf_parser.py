import json
import anthropic
from PyPDF2 import PdfReader
from io import BytesIO

from config import settings


async def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract raw text from a PDF file."""
    reader = PdfReader(BytesIO(file_bytes))
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""
    return text


async def parse_questions_with_llm(paper_text: str) -> list[dict]:
    """
    Use Claude to parse raw paper text into structured questions.
    Returns a list of dicts: [{question_number, body, max_marks, type}, ...]
    """
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        system="""You are a question paper parser. Given the raw text of an exam paper,
extract each question into a structured JSON array.

For each question, return:
- question_number: integer
- body: the full question text including any sub-parts, options (for MCQs), or instructions
- max_marks: integer (0 if not specified)
- type: one of "short", "long", "mcq", "descriptive"

Rules:
- Preserve the exact wording of each question
- For MCQs, include all options (a, b, c, d) in the body
- If a question has sub-parts (a, b, c), keep them together as one question
- Return ONLY valid JSON, no markdown, no explanation

Example output:
[
  {"question_number": 1, "body": "What is the capital of France?", "max_marks": 2, "type": "short"},
  {"question_number": 2, "body": "Explain the process of photosynthesis in detail.", "max_marks": 10, "type": "long"}
]""",
        messages=[
            {"role": "user", "content": f"Parse this question paper:\n\n{paper_text}"}
        ],
    )

    raw = response.content[0].text.strip()

    # Strip markdown fences if present
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1]
        if raw.endswith("```"):
            raw = raw[:-3]
        raw = raw.strip()

    questions = json.loads(raw)
    return questions
