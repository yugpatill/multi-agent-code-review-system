import asyncio
from typing import Callable

from google import genai

from schemas.github import PRInfo
from schemas.review import AgentReview, FinalReview
from .security import SecurityAgent
from .performance import PerformanceAgent
from .quality import CodeQualityAgent
from .test_coverage import TestCoverageAgent
from .meta import MetaAgent


async def run_review(
    pr_info: PRInfo,
    client: genai.Client,
    model: str,
    on_agent_complete: Callable[[AgentReview], None] | None = None,
    parallel: bool = False,
) -> FinalReview:
    """Run all 4 specialized agents, then synthesize with the meta-agent.

    Args:
        pr_info: Parsed PR data with diff text.
        client: Google GenAI client.
        model: Model ID to use (e.g. "gemini-2.0-flash").
        on_agent_complete: Optional callback fired as each agent finishes.
        parallel: If True, run agents concurrently. If False, run sequentially
                  with delays to avoid rate limits (better for free tier).
    """
    agents = [
        SecurityAgent(client, model, "security"),
        PerformanceAgent(client, model, "performance"),
        CodeQualityAgent(client, model, "code_quality"),
        TestCoverageAgent(client, model, "test_coverage"),
    ]

    if parallel:
        # Run all 4 agents concurrently (for paid tiers with higher rate limits)
        async def _run_agent(agent):
            review = await agent.analyze(pr_info)
            if on_agent_complete:
                on_agent_complete(review)
            return review

        reviews: list[AgentReview] = await asyncio.gather(
            *[_run_agent(agent) for agent in agents]
        )
    else:
        # Run sequentially with delay to stay within free tier rate limits
        reviews: list[AgentReview] = []
        for agent in agents:
            review = await agent.analyze(pr_info)
            if on_agent_complete:
                on_agent_complete(review)
            reviews.append(review)
            # Wait between agents to respect free tier rate limits
            await asyncio.sleep(15)

    # Wait before meta-agent call
    if not parallel:
        await asyncio.sleep(15)

    # Synthesize with meta-agent
    meta = MetaAgent(client, model)
    final_review = await meta.synthesize(reviews)

    return final_review
