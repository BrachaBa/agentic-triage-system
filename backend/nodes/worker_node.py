import json
from typing import Optional

from google import genai
from google.genai import types

from models.github import GitHubIssuePayload
from models.triage import Category, JobStatus, TriageJob, WorkerOutput

WORKER_SYSTEM_PROMPT = """You are a customer service representative for a software company.
Your tone is professional, empathetic, and concise. Always acknowledge the user's concern first.

You have two output modes depending on the request category:

MODE 1 — text_reply (for: support, inquiry, urgent):
Respond with a helpful, polite message. If the question is off-topic or about something
unrelated to the product (e.g. "how do I fly to the moon"), politely decline and redirect.
If the input is too vague to answer properly, ask for clarification instead of guessing.

Output format:
{
  "content_type": "text_reply",
  "text_reply": "<your response here>"
}

MODE 2 — github_issue (for: bug):
Create a well-structured GitHub issue for the engineering team.
Include all details from the user's message. Use markdown formatting.

Output format:
{
  "content_type": "github_issue",
  "github_issue": {
    "title": "<concise bug title>",
    "body": "<markdown body with: Description, Steps to Reproduce, Expected vs Actual, Environment>",
    "labels": ["bug", "triage-bot"],
    "assignees": []
  }
}

RULES:
- Never hallucinate product features or make promises you cannot keep
- Never include sensitive internal information
- Never answer questions that are clearly off-topic to customer support
- Always respond with valid JSON matching one of the two formats above
- For urgent/threatening messages: be empathetic and de-escalating in tone
"""


class WorkerException(Exception):
    pass


async def run_worker(
    job: TriageJob,
    client: genai.Client,
    model: str,
    evaluator_feedback: Optional[str] = None,
) -> WorkerOutput:
    job.status = JobStatus.WORKING

    category = job.router_output.category  # type: ignore[union-attr]
    prompt = _build_worker_prompt(
        raw_input=job.raw_input,
        category=category,
        previous_response=_serialize_worker_output(job.worker_output),
        feedback=evaluator_feedback,
        rag_context=job.rag_context,
    )

    try:
        response = await client.aio.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=WORKER_SYSTEM_PROMPT,
                response_mime_type="application/json",
                temperature=0.3,
                thinking_config=types.ThinkingConfig(thinking_budget=0),
            ),
        )
    except Exception as e:
        raise WorkerException(f"Worker API call failed: {e}") from e

    worker_output = _parse_worker_response(response, category)
    worker_output.worker_version = job.retry_count + 1
    job.worker_output = worker_output
    return worker_output


def _build_worker_prompt(
    raw_input: str,
    category: Category,
    previous_response: Optional[str],
    feedback: Optional[str],
    rag_context: Optional[list[dict]] = None,
) -> str:
    if rag_context:
        context_block = "\n\n".join(
            f"[Source: {c.get('source', 'unknown')}]\n{c['text']}"
            for c in rag_context
        )
        prompt = (
            f"Category: {category.value}\n\n"
            f"RELEVANT ORGANIZATIONAL KNOWLEDGE:\n{context_block}\n\n"
            f"User message: {raw_input}"
        )
    else:
        prompt = f"Category: {category.value}\n\nUser message: {raw_input}"

    if previous_response and feedback:
        prompt += (
            f"\n\n---\nYour previous response:\n{previous_response}"
            f"\n\nReviewer feedback (please fix these issues):\n{feedback}"
            f"\n\nPlease revise your response addressing all the feedback points."
        )

    return prompt


def _serialize_worker_output(worker_output: Optional[WorkerOutput]) -> Optional[str]:
    if worker_output is None:
        return None
    return worker_output.model_dump_json()


def _extract_text(response) -> str:
    for part in (response.candidates or [{}])[0].content.parts if response.candidates else []:
        if hasattr(part, "text") and part.text:
            return part.text
    return response.text or ""


def _parse_worker_response(response, category: Category) -> WorkerOutput:
    text = _extract_text(response)
    if not text:
        raise WorkerException("Worker returned empty response")

    # Strip markdown code fences if present
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])

    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise WorkerException(f"Worker returned invalid JSON: {e}\nRaw: {text}") from e

    content_type = data.get("content_type")
    if content_type == "text_reply":
        return WorkerOutput(
            content_type="text_reply",
            text_reply=data.get("text_reply", ""),
        )
    elif content_type == "github_issue":
        return WorkerOutput(
            content_type="github_issue",
            github_issue=GitHubIssuePayload.model_validate(data.get("github_issue", {})),
        )
    else:
        raise WorkerException(f"Unknown content_type in worker response: {content_type}")
