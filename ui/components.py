import streamlit as st

from schemas.review import AgentFinding, Severity


SEVERITY_COLORS = {
    Severity.critical: "#dc2626",
    Severity.high: "#ea580c",
    Severity.medium: "#ca8a04",
    Severity.low: "#2563eb",
    Severity.info: "#6b7280",
}

SEVERITY_EMOJI = {
    Severity.critical: "🔴",
    Severity.high: "🟠",
    Severity.medium: "🟡",
    Severity.low: "🔵",
    Severity.info: "⚪",
}


def severity_badge(severity: Severity) -> str:
    color = SEVERITY_COLORS[severity]
    return (
        f'<span style="background-color:{color};color:white;padding:2px 8px;'
        f'border-radius:4px;font-size:0.8em;font-weight:bold;">'
        f"{severity.value.upper()}</span>"
    )


def score_gauge(score: int, label: str = "Score") -> None:
    """Render a score as a colored metric."""
    if score >= 80:
        delta_color = "normal"
    elif score >= 60:
        delta_color = "off"
    else:
        delta_color = "inverse"

    color = "#22c55e" if score >= 80 else "#ca8a04" if score >= 60 else "#dc2626"
    st.markdown(
        f"### {label}\n"
        f'<div style="font-size:3em;font-weight:bold;color:{color};">{score}/100</div>',
        unsafe_allow_html=True,
    )


def finding_card(finding: AgentFinding) -> None:
    """Render a single finding as an expandable card."""
    badge = severity_badge(finding.severity)
    location = ""
    if finding.file_path:
        location = f"`{finding.file_path}`"
        if finding.line_start:
            location += f" L{finding.line_start}"
            if finding.line_end and finding.line_end != finding.line_start:
                location += f"-L{finding.line_end}"

    emoji = SEVERITY_EMOJI[finding.severity]
    with st.expander(f"{emoji} {finding.title} — {finding.severity.value.upper()}"):
        if location:
            st.markdown(f"**Location:** {location}")
        st.markdown(f"**Severity:** {badge}", unsafe_allow_html=True)
        st.markdown(f"**Issue:** {finding.description}")
        st.markdown(f"**Suggestion:** {finding.suggestion}")


def recommendation_badge(recommendation: str) -> None:
    """Render the approval recommendation as a styled badge."""
    colors = {
        "approve": ("#22c55e", "APPROVE"),
        "request_changes": ("#dc2626", "REQUEST CHANGES"),
        "comment": ("#ca8a04", "COMMENT"),
    }
    color, label = colors.get(recommendation, ("#6b7280", recommendation.upper()))
    st.markdown(
        f'<div style="display:inline-block;background-color:{color};color:white;'
        f'padding:8px 16px;border-radius:8px;font-size:1.2em;font-weight:bold;">'
        f"{label}</div>",
        unsafe_allow_html=True,
    )
