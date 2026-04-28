import httpx

from models.github import GitHubIssueCreated, GitHubIssuePayload

GITHUB_API_BASE = "https://api.github.com"


class GitHubAPIError(Exception):
    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        super().__init__(f"GitHub API error {status_code}: {message}")


class GitHubClient:
    def __init__(self, token: str, repo: str):
        self._repo = repo
        self._client = httpx.AsyncClient(
            base_url=GITHUB_API_BASE,
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
            timeout=30.0,
        )

    async def create_issue(self, payload: GitHubIssuePayload) -> GitHubIssueCreated:
        response = await self._client.post(
            f"/repos/{self._repo}/issues",
            json={
                "title": payload.title,
                "body": payload.body,
                "labels": payload.labels,
                "assignees": payload.assignees,
            },
        )
        if response.status_code not in (200, 201):
            raise GitHubAPIError(response.status_code, response.text)

        data = response.json()
        return GitHubIssueCreated(
            issue_number=data["number"],
            html_url=data["html_url"],
            title=data["title"],
        )

    async def close(self) -> None:
        await self._client.aclose()
