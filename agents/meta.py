import json
import time

from google import genai
from google.genai import types

from schemas.review import AgentFinding, AgentReview, FinalReview


FINAL_REVIEW_SCHEMA = {
    "type": "object",
    "properties": {
        "overall_score": {
            "type": "integer",
            "description": "Aggregate health score 0-100 across all dimensions",
        },
        "executive_summary": {
            "type": "string",
            "description": "2-4 sentence high-level synthesis for the PR author",
        },
        "top_issues": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string"},
                    "line_start": {"type": "integer"},
                    "line_end": {"type": "integer"},
                    "severity": {
                        "type": "string",
                        "enum": ["critical", "high", "medium", "low", "info"],
                    },
                    "title": {"type": "string"},
                    "description": {"type": "string"},
                    "suggestion": {"type": "string"},
                },
                "required": ["severity", "title", "description", "suggestion"],
            },
            "description": "Deduplicated, priority-sorted list of the most important issues",
        },
        "approval_recommendation": {
            "type": "string",
            "enum": ["approve", "request_changes", "comment"],
            "description": "Overall recommendation",
        },
    },
    "required": ["overall_score", "executive_summary", "top_issues", "approval_recommendation"],
}

META_SYSTEM_PROMPT = """You are a lead engineer synthesizing code review feedback from four specialized agents:
Security, Performance, Code Quality, and Test Coverage.

Your job:
1. DEDUPLICATE: Multiple agents may flag the same issue. Merge duplicates into a single finding, keeping the most informative description and the highest severity.
2. PRIORITIZE: Rank issues by real-world impact. A critical security flaw outranks a naming nitpick.
3. CALIBRATE: If agents disagree on severity, use your judgment. Explain your reasoning in the description.
4. SYNTHESIZE: Write a concise executive summary that tells the PR author what matters most.
5. RECOMMEND: Based on the findings:
   - "approve" if no critical/high issues and overall quality is good
   - "request_changes" if there are critical or multiple high-severity issues
   - "comment" if there are only medium/low issues worth discussing

Be fair, actionable, and concise. The PR author should be able to act on your review immediately."""


class MetaAgent:
    def __init__(self, client: genai.Client, model: str):
        self.client = client
        self.model = model

    async def synthesize(self, reviews: list[AgentReview], max_retries: int = 3) -> FinalReview:
        import asyncio as _asyncio

        start = time.perf_counter()

        reviews_json = []
        for r in reviews:
            reviews_json.append({
                "agent": r.agent_name,
                "score": r.score,
                "summary": r.summary,
                "findings": [f.model_dump(mode="json") for f in r.findings],
            })

        user_message = (
            "Here are the reviews from four specialized code review agents. "
            "Synthesize them into a single final review.\n\n"
            f"{json.dumps(reviews_json, indent=2)}"
        )

        for attempt in range(max_retries):
            try:
                if attempt > 0:
                    await _asyncio.sleep(15 * attempt)

                response = await self.client.aio.models.generate_content(
                    model=self.model,
                    contents=user_message,
                    config=types.GenerateContentConfig(
                        system_instruction=META_SYSTEM_PROMPT,
                        response_mime_type="application/json",
                        response_schema=FINAL_REVIEW_SCHEMA,
                        temperature=0.2,
                    ),
                )

                result = json.loads(response.text)
                break
            except Exception as e:
                if attempt == max_retries - 1:
                    raise
                err_str = str(e)
                if not any(x in err_str for x in ["429", "RESOURCE_EXHAUSTED", "503", "UNAVAILABLE"]):
                    raise

        top_issues = [AgentFinding(**f) for f in result.get("top_issues", [])]

        return FinalReview(
            overall_score=max(0, min(100, result["overall_score"])),
            executive_summary=result["executive_summary"],
            agent_reviews=reviews,
            top_issues=top_issues,
            approval_recommendation=result["approval_recommendation"],
        )
