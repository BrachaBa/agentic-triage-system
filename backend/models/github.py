from pydantic import BaseModel


class GitHubIssuePayload(BaseModel):
    title: str
    body: str
    labels: list[str] = ["bug", "triage-bot"]
    assignees: list[str] = []


class GitHubIssueCreated(BaseModel):
    issue_number: int
    html_url: str
    title: str
