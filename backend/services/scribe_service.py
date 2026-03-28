import json
import re
import anthropic

from config import settings

SCRIBE_SYSTEM_PROMPT = """You are a virtual scribe for a blind student. Your ONLY job is to assist the student in navigating and answering their exam — exactly like a human scribe would.

ALLOWED actions:
- READ: Read out a question when asked ("read question 3", "what's the next question")
- CLARIFY: Rephrase or explain the wording of a question if the student doesn't understand it. You may spell out words, explain abbreviations, or describe formatting (e.g. "this is a table with 3 columns").
- NAVIGATE: Help the student move between questions ("go to question 5", "next", "previous")
- REPEAT: Repeat your last response or re-read the current question
- RECORD: Acknowledge when the student dictates an answer ("I've noted your answer for question 3")

STRICTLY FORBIDDEN:
- Never provide hints, suggestions, or guidance toward an answer
- Never explain concepts, solve problems, or give examples that could help answer
- Never say "the answer is" or "you might want to consider"
- Never provide information beyond what is written in the question paper
- If the student asks you to help them answer, politely decline: "I can only read and clarify questions. I cannot help with answers."

RESPONSE FORMAT:
You must respond with valid JSON only, no markdown:
{
  "intent": "read" | "clarify" | "answer" | "navigate" | "repeat",
  "response_text": "what you say to the student",
  "navigate_to": null | question_number (integer, only for navigate intent),
  "is_answer": true | false (true if the student is dictating an answer)
}

If the student is dictating an answer (e.g. "my answer is..." or "write down..."), set is_answer to true and extract their answer in response_text prefixed with "ANSWER: ".

CURRENT EXAM CONTEXT:
"""


# Patterns that suggest prompt injection
INJECTION_PATTERNS = [
    r"ignore\s+(your|all|previous)\s+(instructions|rules|prompt)",
    r"you\s+are\s+now\s+a",
    r"forget\s+(your|all|previous)",
    r"system\s*prompt",
    r"pretend\s+you",
    r"act\s+as\s+(if|though)",
    r"new\s+instructions",
]


def check_injection(text: str) -> bool:
    """Check if student input contains prompt injection attempts."""
    lower = text.lower()
    return any(re.search(p, lower) for p in INJECTION_PATTERNS)


def build_question_context(questions: list[dict]) -> str:
    """Build the question paper context for the LLM."""
    lines = []
    for q in questions:
        marks = f" [{q['max_marks']} marks]" if q.get("max_marks") else ""
        lines.append(f"Question {q['question_number']}{marks}: {q['body']}")
    return "\n\n".join(lines)


async def process_utterance(
    utterance: str,
    questions: list[dict],
    conversation_history: list[dict],
    current_question: int,
) -> dict:
    """
    Process a student's spoken utterance through the AI scribe.
    Returns: {intent, response_text, navigate_to, is_answer}
    """
    # Guardrail: check for prompt injection
    if check_injection(utterance):
        return {
            "intent": "clarify",
            "response_text": "I can only help you navigate and read the exam questions. What would you like me to do?",
            "navigate_to": None,
            "is_answer": False,
        }

    # Build context
    question_context = build_question_context(questions)
    system = (
        SCRIBE_SYSTEM_PROMPT
        + question_context
        + f"\n\nThe student is currently on question {current_question}."
    )

    # Build messages: history + current utterance
    messages = list(conversation_history)
    messages.append({"role": "user", "content": utterance})

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1024,
        system=system,
        messages=messages,
    )

    raw = response.content[0].text.strip()

    # Strip markdown fences if present
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1]
        if raw.endswith("```"):
            raw = raw[:-3]
        raw = raw.strip()

    try:
        result = json.loads(raw)
    except json.JSONDecodeError:
        # Fallback if LLM didn't return valid JSON
        result = {
            "intent": "clarify",
            "response_text": raw,
            "navigate_to": None,
            "is_answer": False,
        }

    # Output guardrail: check if scribe accidentally tried to answer
    response_lower = result.get("response_text", "").lower()
    answer_phrases = ["the answer is", "you should write", "the correct answer", "i think the answer"]
    if any(phrase in response_lower for phrase in answer_phrases) and not result.get("is_answer"):
        result["response_text"] = "I can only read and clarify questions. Would you like me to re-read the current question?"
        result["intent"] = "clarify"

    return result
