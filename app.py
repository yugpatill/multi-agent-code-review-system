import asyncio
from datetime import datetime, timezone

import streamlit as st
from google import genai

from config import Settings
from schemas.github import PRInfo
from github_client.client import fetch_pr, parse_pr_url, parse_raw_diff
from agents.runner import run_review
from observability.tracing import build_trace
from ui.render import render_review

# --- Page config ---
st.set_page_config(
    page_title="Multi-Agent Code Review",
    page_icon="🔍",
    layout="wide",
)

st.title("🔍 Multi-Agent Code Review System")
st.caption("4 specialized AI agents analyze your PR in parallel, then a meta-agent synthesizes the results.")

# --- Sidebar ---
with st.sidebar:
    st.header("Configuration")
    gemini_key = st.text_input(
        "Gemini API Key",
        type="password",
        value=Settings().gemini_api_key,
        help="Required. Get a free key from Google AI Studio.",
    )
    github_token = st.text_input(
        "GitHub Token (optional)",
        type="password",
        value=Settings().github_token,
        help="Optional. Needed for private repos and higher rate limits.",
    )
    model = st.selectbox(
        "Model",
        ["gemini-2.0-flash", "gemini-2.5-flash", "gemini-1.5-flash", "gemini-1.5-pro"],
        index=0,
    )
    parallel_mode = st.toggle(
        "Parallel mode (paid tier)",
        value=False,
        help="Enable for paid Gemini plans. Disable (default) to run agents sequentially and avoid rate limits on the free tier.",
    )

    st.divider()
    st.markdown(
        "**How it works:**\n"
        "1. Paste a GitHub PR URL or raw diff\n"
        "2. Four agents analyze in parallel:\n"
        "   - 🔒 Security\n"
        "   - ⚡ Performance\n"
        "   - ✨ Code Quality\n"
        "   - 🧪 Test Coverage\n"
        "3. A meta-agent synthesizes findings\n"
        "4. Get a unified, prioritized review"
    )

# --- Input ---
input_mode = st.radio("Input mode", ["GitHub PR URL", "Paste diff"], horizontal=True)

pr_url = None
diff_text = None

if input_mode == "GitHub PR URL":
    pr_url = st.text_input("GitHub PR URL", placeholder="https://github.com/owner/repo/pull/123")
    if pr_url:
        try:
            owner, repo, pr_number = parse_pr_url(pr_url)
            st.success(f"Parsed: {owner}/{repo}#{pr_number}")
        except ValueError as e:
            st.error(str(e))
            pr_url = None
else:
    diff_text = st.text_area(
        "Paste your diff here",
        height=300,
        placeholder="diff --git a/file.py b/file.py\n--- a/file.py\n+++ b/file.py\n@@ -1,3 +1,4 @@\n ...",
    )

# --- Run review ---
if st.button("🚀 Run Review", type="primary", disabled=not gemini_key):
    if not gemini_key:
        st.error("Please enter your Gemini API key in the sidebar.")
        st.stop()

    # Build PRInfo
    with st.spinner("Fetching PR data..."):
        try:
            if input_mode == "GitHub PR URL":
                if not pr_url:
                    st.error("Please enter a valid PR URL.")
                    st.stop()
                owner, repo, pr_number = parse_pr_url(pr_url)
                pr_info = fetch_pr(owner, repo, pr_number, token=github_token)
            else:
                if not diff_text or not diff_text.strip():
                    st.error("Please paste a diff.")
                    st.stop()
                pr_info = parse_raw_diff(diff_text)

            if not pr_info.diff_text.strip():
                st.error("No diff content found.")
                st.stop()

        except Exception as e:
            st.error(f"Failed to fetch PR: {e}")
            st.stop()

    # Truncate large diffs
    settings = Settings()
    if len(pr_info.diff_text) > settings.max_diff_size:
        pr_info.diff_text = pr_info.diff_text[: settings.max_diff_size]
        st.warning(f"Diff truncated to {settings.max_diff_size:,} characters.")

    # Show PR info
    if pr_info.title:
        st.info(f"**{pr_info.title}** — {len(pr_info.changed_files)} files changed")

    # Create agent status containers
    st.markdown("### Agent Analysis")
    status_cols = st.columns(4)
    agent_labels = ["🔒 Security", "⚡ Performance", "✨ Code Quality", "🧪 Test Coverage"]
    status_containers = []
    for col, label in zip(status_cols, agent_labels):
        with col:
            status_containers.append(st.status(label, state="running"))

    meta_status = st.status("🧠 Meta-Agent Synthesis", state="running")

    # Create Gemini client
    client = genai.Client(api_key=gemini_key)
    start_time = datetime.now(timezone.utc)

    completed_agents: list[str] = []

    def on_agent_complete(review):
        completed_agents.append(review.agent_name)
        agent_order = ["security", "performance", "code_quality", "test_coverage"]
        for i, name in enumerate(agent_order):
            if name in completed_agents:
                status_containers[i].update(state="complete")

    # Run async review
    try:
        final_review = asyncio.run(
            run_review(pr_info, client, model, on_agent_complete=on_agent_complete, parallel=parallel_mode)
        )
    except Exception as e:
        for sc in status_containers:
            sc.update(state="error")
        meta_status.update(state="error")

        error_msg = str(e)
        if "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg:
            st.error(
                "**Rate limit exceeded.** Your Gemini free tier quota is exhausted. Options:\n"
                "1. **Wait** for quota to reset (usually at midnight Pacific time)\n"
                "2. **Switch model** — try `gemini-1.5-flash` in the sidebar\n"
                "3. **New API key** — create one from a different Google account at [Google AI Studio](https://aistudio.google.com/apikey)\n"
                "4. **Upgrade** to Gemini paid tier for higher limits"
            )
        elif "503" in error_msg or "UNAVAILABLE" in error_msg:
            st.error(
                "**Gemini servers are overloaded.** This is a temporary Google-side issue.\n\n"
                "Try again in a minute, or switch to a different model in the sidebar."
            )
        else:
            st.error(f"Review failed: {e}")
        st.stop()

    end_time = datetime.now(timezone.utc)

    # Mark all complete
    for sc in status_containers:
        sc.update(state="complete")
    meta_status.update(state="complete")

    # Build trace
    trace = build_trace(final_review, start_time, end_time)

    # Store in session state
    st.session_state["final_review"] = final_review
    st.session_state["trace"] = trace

# --- Render results ---
if "final_review" in st.session_state:
    st.divider()
    render_review(
        st.session_state["final_review"],
        st.session_state.get("trace"),
    )
