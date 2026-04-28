import json
from unittest.mock import AsyncMock, MagicMock

import pytest


def _make_gemini_response(text: str):
    """Wraps a text string in a minimal Gemini response mock."""
    response = MagicMock()
    response.text = text
    return response


def make_router_response(
    category: str,
    confidence: float = 0.9,
    requires_hitl: bool = False,
    is_injection: bool = False,
):
    data = {
        "category": category,
        "confidence": confidence,
        "requires_hitl": requires_hitl,
        "reasoning": "test classification",
        "is_injection": is_injection,
    }
    return _make_gemini_response(json.dumps(data))


def make_worker_response(content_type: str = "text_reply", text: str = "Test reply"):
    if content_type == "text_reply":
        payload = {"content_type": "text_reply", "text_reply": text}
    else:
        payload = {
            "content_type": "github_issue",
            "github_issue": {
                "title": "Bug: test issue",
                "body": "## Description\nTest bug\n\n## Steps\n1. Do thing\n\n## Expected\nWorks\n\n## Actual\nFails",
                "labels": ["bug", "triage-bot"],
                "assignees": [],
            },
        }
    return _make_gemini_response(json.dumps(payload))


def make_evaluator_response(
    verdict: str = "pass",
    score: float = 0.9,
    feedback: str = None,
    issues: list = None,
):
    data = {
        "verdict": verdict,
        "score": score,
        "feedback": feedback,
        "issues": issues or [],
    }
    return _make_gemini_response(json.dumps(data))


def make_mock_github(url="https://github.com/test/repo/issues/1"):
    gh = AsyncMock()
    issue = MagicMock()
    issue.html_url = url
    issue.issue_number = 1
    issue.title = "Test issue"
    gh.create_issue = AsyncMock(return_value=issue)
    return gh
