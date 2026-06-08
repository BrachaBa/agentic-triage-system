from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from google import genai

from .pipeline import answer_question
from .store import RAGSystem

if TYPE_CHECKING:
    pass

EVAL_QA_PAIRS: list[dict] = [
    {
        "question": "What is our standard refund window for digital products?",
        "expected_keywords": ["30 days", "digital", "refund"],
    },
    {
        "question": "How long does it take to process a refund?",
        "expected_keywords": ["5-7 business days", "processing"],
    },
    {
        "question": "What is the SLA for P1 critical issues?",
        "expected_keywords": ["P1", "4 hours", "critical"],
    },
    {
        "question": "How do I escalate an issue to the engineering team?",
        "expected_keywords": ["escalat", "engineering", "ticket"],
    },
    {
        "question": "Is the mobile app login bug currently known?",
        "expected_keywords": ["login", "mobile", "bug", "known"],
    },
    {
        "question": "What is the refund policy for physical goods?",
        "expected_keywords": ["physical", "30 days", "unopened"],
    },
    {
        "question": "Which products are excluded from the refund policy?",
        "expected_keywords": ["subscription", "service fee", "excluded", "non-refundable"],
    },
]

JUDGE_PROMPT_TEMPLATE = """You are an evaluation judge. Score the following answer on a scale from 1 to 5.

Question: {question}
Answer: {answer}
Expected keywords that should appear: {keywords}

Scoring rubric:
5 - Answer is fully correct, contains all expected keywords, and is well-explained.
4 - Answer is mostly correct, contains most expected keywords.
3 - Answer is partially correct or missing some important keywords.
2 - Answer is vague or mostly incorrect.
1 - Answer is wrong or completely off-topic.

Reply with ONLY a JSON object in the format: {{"score": <1-5>, "reason": "<brief explanation>"}}"""


async def _judge_answer(
    question: str,
    answer: str,
    expected_keywords: list[str],
    client: genai.Client,
    model: str = "gemini-2.5-flash",
) -> dict:
    prompt = JUDGE_PROMPT_TEMPLATE.format(
        question=question,
        answer=answer,
        keywords=", ".join(expected_keywords),
    )
    response = await client.aio.models.generate_content(model=model, contents=prompt)
    raw = (response.text or "").strip()
    try:
        import json
        # Strip markdown code fences if present
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        return json.loads(raw.strip())
    except Exception:
        return {"score": 0, "reason": f"Failed to parse judge response: {raw[:200]}"}


async def run_evals(
    client: genai.Client,
    rag_system: RAGSystem,
    model: str = "gemini-2.5-flash",
    qa_pairs: list[dict] | None = None,
) -> dict:
    """
    Run evaluation harness. Returns a summary dict with per-question results and aggregate score.
    """
    pairs = qa_pairs if qa_pairs is not None else EVAL_QA_PAIRS
    results = []

    for pair in pairs:
        question = pair["question"]
        expected_keywords = pair.get("expected_keywords", [])

        answer = await answer_question(question, client, model=model, rag_system=rag_system)
        judgment = await _judge_answer(question, answer, expected_keywords, client, model=model)

        results.append(
            {
                "question": question,
                "answer": answer,
                "expected_keywords": expected_keywords,
                "score": judgment.get("score", 0),
                "reason": judgment.get("reason", ""),
            }
        )

    scores = [r["score"] for r in results if r["score"] > 0]
    avg_score = round(sum(scores) / len(scores), 2) if scores else 0.0

    return {
        "average_score": avg_score,
        "total_questions": len(pairs),
        "results": results,
    }
