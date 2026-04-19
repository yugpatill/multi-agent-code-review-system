from enum import Enum

from pydantic import BaseModel, Field


class Severity(str, Enum):
    critical = "critical"
    high = "high"
    medium = "medium"
    low = "low"
    info = "info"


class AgentFinding(BaseModel):
    file_path: str | None = Field(None, description="Path of the affected file")
    line_start: int | None = Field(None, description="Starting line number")
    line_end: int | None = Field(None, description="Ending line number")
    severity: Severity = Field(description="Issue severity level")
    title: str = Field(description="Short title of the finding")
    description: str = Field(description="Detailed explanation of the issue")
    suggestion: str = Field(description="Actionable fix or improvement suggestion")


class AgentReview(BaseModel):
    agent_name: str = Field(description="Name of the reviewing agent")
    findings: list[AgentFinding] = Field(default_factory=list, description="List of issues found")
    summary: str = Field(description="Overall summary from this agent's perspective")
    score: int = Field(ge=0, le=100, description="Health score 0-100 from this agent's lens")
    latency_ms: float = Field(default=0.0, description="Time taken for analysis in milliseconds")


class FinalReview(BaseModel):
    overall_score: int = Field(ge=0, le=100, description="Aggregate health score")
    executive_summary: str = Field(description="High-level synthesis of all agent reviews")
    agent_reviews: list[AgentReview] = Field(description="Individual agent reviews")
    top_issues: list[AgentFinding] = Field(description="Deduplicated top issues sorted by severity")
    approval_recommendation: str = Field(
        description="One of: approve, request_changes, comment"
    )
