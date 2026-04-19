import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from schemas.review import AgentReview, FinalReview, Severity


@dataclass
class AgentTrace:
    agent_name: str
    latency_ms: float
    finding_count: int
    severity_distribution: dict[str, int] = field(default_factory=dict)
    error: str | None = None


@dataclass
class ReviewTrace:
    trace_id: str
    started_at: datetime
    completed_at: datetime
    total_latency_ms: float
    agent_traces: list[AgentTrace] = field(default_factory=list)


def build_trace(final_review: FinalReview, start_time: datetime, end_time: datetime) -> ReviewTrace:
    """Build a ReviewTrace from a completed FinalReview."""
    agent_traces = []
    for review in final_review.agent_reviews:
        severity_dist: dict[str, int] = {}
        for finding in review.findings:
            key = finding.severity.value
            severity_dist[key] = severity_dist.get(key, 0) + 1

        error = None
        if review.summary.startswith("Agent failed:"):
            error = review.summary

        agent_traces.append(
            AgentTrace(
                agent_name=review.agent_name,
                latency_ms=review.latency_ms,
                finding_count=len(review.findings),
                severity_distribution=severity_dist,
                error=error,
            )
        )

    total_ms = (end_time - start_time).total_seconds() * 1000

    return ReviewTrace(
        trace_id=str(uuid.uuid4()),
        started_at=start_time,
        completed_at=end_time,
        total_latency_ms=total_ms,
        agent_traces=agent_traces,
    )
