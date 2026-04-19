from schemas.review import Severity, AgentFinding, AgentReview, FinalReview
from schemas.github import PRInfo, ChangedFile


def test_agent_finding_creation():
    finding = AgentFinding(
        file_path="src/auth.py",
        line_start=42,
        line_end=45,
        severity=Severity.high,
        title="Hardcoded API key",
        description="API key is hardcoded in source.",
        suggestion="Use environment variables.",
    )
    assert finding.severity == Severity.high
    assert finding.file_path == "src/auth.py"


def test_agent_review_creation():
    review = AgentReview(
        agent_name="security",
        findings=[],
        summary="No issues found.",
        score=95,
        latency_ms=1234.5,
    )
    assert review.score == 95
    assert review.agent_name == "security"


def test_final_review_creation():
    review = FinalReview(
        overall_score=85,
        executive_summary="Looks good overall.",
        agent_reviews=[],
        top_issues=[],
        approval_recommendation="approve",
    )
    assert review.approval_recommendation == "approve"


def test_pr_info_creation():
    pr = PRInfo(
        owner="octocat",
        repo="hello-world",
        pr_number=1,
        title="Test PR",
        description="A test",
        diff_text="diff --git a/file.py b/file.py",
        changed_files=[
            ChangedFile(filename="file.py", patch="@@ -1 +1 @@", status="modified")
        ],
    )
    assert pr.pr_number == 1
    assert len(pr.changed_files) == 1
