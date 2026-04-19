import streamlit as st

from schemas.review import FinalReview
from observability.tracing import ReviewTrace
from .components import score_gauge, finding_card, recommendation_badge, SEVERITY_EMOJI


AGENT_LABELS = {
    "security": "🔒 Security",
    "performance": "⚡ Performance",
    "code_quality": "✨ Code Quality",
    "test_coverage": "🧪 Test Coverage",
}


def render_review(final_review: FinalReview, trace: ReviewTrace | None = None) -> None:
    """Render the complete final review in the Streamlit dashboard."""

    # Header row: score + recommendation
    col1, col2 = st.columns([1, 2])
    with col1:
        score_gauge(final_review.overall_score, "Overall Score")
    with col2:
        st.markdown("### Recommendation")
        recommendation_badge(final_review.approval_recommendation)
        st.markdown("")
        st.markdown(f"*{final_review.executive_summary}*")

    st.divider()

    # Top issues
    if final_review.top_issues:
        st.markdown("## Top Issues")
        for finding in final_review.top_issues:
            finding_card(finding)

    st.divider()

    # Per-agent tabs
    st.markdown("## Agent Reviews")
    agent_names = [r.agent_name for r in final_review.agent_reviews]
    tab_labels = [AGENT_LABELS.get(name, name) for name in agent_names]
    tabs = st.tabs(tab_labels)

    for tab, review in zip(tabs, final_review.agent_reviews):
        with tab:
            col_a, col_b, col_c = st.columns(3)
            with col_a:
                score_gauge(review.score, "Agent Score")
            with col_b:
                st.metric("Findings", len(review.findings))
            with col_c:
                st.metric("Latency", f"{review.latency_ms:.0f}ms")

            st.markdown(f"**Summary:** {review.summary}")

            if review.findings:
                for finding in review.findings:
                    finding_card(finding)
            else:
                st.success("No issues found!")

    # Observability panel
    if trace:
        with st.expander("📊 Observability & Trace Info"):
            st.markdown(f"**Trace ID:** `{trace.trace_id}`")
            st.markdown(f"**Total Latency:** {trace.total_latency_ms:.0f}ms")

            # Latency comparison chart
            agent_data = {
                AGENT_LABELS.get(t.agent_name, t.agent_name): t.latency_ms
                for t in trace.agent_traces
            }
            st.bar_chart(agent_data)

            # Severity distribution
            st.markdown("**Severity Distribution:**")
            for at in trace.agent_traces:
                if at.severity_distribution:
                    label = AGENT_LABELS.get(at.agent_name, at.agent_name)
                    dist_str = ", ".join(
                        f"{SEVERITY_EMOJI.get(k, '')} {k}: {v}"
                        for k, v in at.severity_distribution.items()
                    )
                    st.markdown(f"- {label}: {dist_str}")
                if at.error:
                    st.error(f"{at.agent_name}: {at.error}")
