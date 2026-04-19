import json
import time
from abc import ABC, abstractmethod

from google import genai
from google.genai import types

from schemas.review import AgentFinding, AgentReview, Severity
from schemas.github import PRInfo


# JSON schema for structured output — shared by all agents
REVIEW_SCHEMA = {
    "type": "object",
    "properties": {
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Path of the affected file"},
                    "line_start": {"type": "integer", "description": "Starting line number"},
                    "line_end": {"type": "integer", "description": "Ending line number"},
                    "severity": {
                        "type": "string",
                        "enum": ["critical", "high", "medium", "low", "info"],
                        "description": "Issue severity",
                    },
                    "title": {"type": "string", "description": "Short title of the finding"},
                    "description": {"type": "string", "description": "Detailed explanation"},
                    "suggestion": {"type": "string", "description": "Actionable fix suggestion"},
                },
                "required": ["severity", "title", "description", "suggestion"],
            },
            "description": "List of issues found",
        },
        "summary": {"type": "string", "description": "Overall summary from your perspective"},
        "score": {
            "type": "integer",
            "description": "Health score 0-100",
        },
    },
    "required": ["findings", "summary", "score"],
}


class BaseAgent(ABC):
    """Abstract base for all review agents. Subclasses only need to provide a system prompt."""

    def __init__(self, client: genai.Client, model: str, agent_name: str):
        self.client = client
        self.model = model
        self.agent_name = agent_name

    @abstractmethod
    def system_prompt(self) -> str:
        ...

    def _build_user_message(self, pr_info: PRInfo) -> str:
        header = ""
        if pr_info.title:
            header = f"PR: {pr_info.title}\n"
        if pr_info.description:
            header += f"Description: {pr_info.description}\n"
        if pr_info.changed_files:
            files = ", ".join(f.filename for f in pr_info.changed_files)
            header += f"Changed files: {files}\n"

        return f"{header}\n--- DIFF ---\n{pr_info.diff_text}"

    async def analyze(self, pr_info: PRInfo, max_retries: int = 3) -> AgentReview:
        import asyncio as _asyncio

        start = time.perf_counter()
        last_error = None

        for attempt in range(max_retries):
            try:
                if attempt > 0:
                    wait = 15 * attempt  # 15s, 30s backoff
                    await _asyncio.sleep(wait)

                response = await self.client.aio.models.generate_content(
                    model=self.model,
                    contents=self._build_user_message(pr_info),
                    config=types.GenerateContentConfig(
                        system_instruction=self.system_prompt(),
                        response_mime_type="application/json",
                        response_schema=REVIEW_SCHEMA,
                        temperature=0.2,
                    ),
                )

                result = json.loads(response.text)

                findings = [AgentFinding(**f) for f in result.get("findings", [])]
                latency_ms = (time.perf_counter() - start) * 1000

                return AgentReview(
                    agent_name=self.agent_name,
                    findings=findings,
                    summary=result["summary"],
                    score=max(0, min(100, result["score"])),
                    latency_ms=latency_ms,
                )

            except Exception as e:
                last_error = e
                # Retry on rate limit and server overload errors
                err_str = str(e)
                if not any(x in err_str for x in ["429", "RESOURCE_EXHAUSTED", "503", "UNAVAILABLE"]):
                    break

        latency_ms = (time.perf_counter() - start) * 1000
        return AgentReview(
            agent_name=self.agent_name,
            findings=[],
            summary=f"Agent failed: {last_error}",
            score=0,
            latency_ms=latency_ms,
        )
