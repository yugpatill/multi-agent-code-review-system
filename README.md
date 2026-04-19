# 🔍 Multi-Agent Code Review System

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.11+-blue.svg)
![Gemini](https://img.shields.io/badge/powered%20by-Google%20Gemini-orange.svg)
![Streamlit](https://img.shields.io/badge/built%20with-Streamlit-red.svg)

> **4 specialized AI agents analyze your pull request in parallel — each from a different lens — then a meta-agent synthesizes their outputs into a single, prioritized, actionable review.**

Built with Google Gemini, Streamlit, Pydantic, and asyncio. Supports GitHub PR URLs and raw diffs. Free to run on the Gemini free tier.

---

## 📸 Demo

### Input → Agents Running → Results

| Step | Screenshot |
|------|-----------|
| Paste a diff and hit Run Review | ![Input](Screenshots/01_input_paste_diff.png) |
| Overall score + top issues synthesized by meta-agent | ![Score](Screenshots/02_overall_score_top_issues.png) |
| Top issues expanded with file locations and suggestions | ![Top Issues](Screenshots/03_top_issues_expanded.png) |

### Per-Agent Reviews

| Agent | Screenshot |
|-------|-----------|
| 🔒 Security — 5/100, 14 findings (3 critical SQL injections, hardcoded secrets, MD5 hashing) | ![Security](Screenshots/04_security_agent.png) |
| ⚡ Performance — 40/100, 7 findings (N+1 queries, inefficient aggregation) | ![Performance](Screenshots/05_performance_agent.png) |
| ✨ Code Quality — 20/100, 25 findings (dead code, missing error handling, SOLID violations) | ![Quality](Screenshots/06_code_quality_agent.png) |
| 🧪 Test Coverage — 25/100, 24 findings (missing edge cases, weak assertions) | ![Tests](Screenshots/07_test_coverage_agent.png) |

### Observability Panel

| Trace ID, latency chart, and severity distribution across all agents |
|------|
| ![Observability](Screenshots/08_observability_and_trace_info.png) |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Streamlit Dashboard                      │
│         (GitHub PR URL  /  Paste diff)                       │
└─────────────────────┬───────────────────────────────────────┘
                      │ PRInfo (diff text, metadata)
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                    Runner (asyncio)                          │
│   ┌─────────────┐  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐  │
│   │  🔒 Security │  │ ⚡ Perf     │  │ ✨ Quality   │  │ 🧪 Tests     │  │
│   │   Agent     │  │   Agent     │  │   Agent      │  │   Agent      │  │
│   └──────┬──────┘  └──────┬──────┘  └──────┬───────┘  └──────┬───────┘  │
│          └────────────────┴─────────────────┴─────────────────┘          │
│                                    │ 4 × AgentReview                     │
└────────────────────────────────────┼────────────────────────────────────┘
                                     ▼
┌─────────────────────────────────────────────────────────────┐
│                     🧠 Meta-Agent                            │
│   Deduplicates · Prioritizes · Calibrates · Recommends       │
└─────────────────────────────────────────────────────────────┘
                                     │ FinalReview
                                     ▼
┌─────────────────────────────────────────────────────────────┐
│              Streamlit Results Dashboard                     │
│   Overall Score · Top Issues · Per-Agent Tabs · Trace Info   │
└─────────────────────────────────────────────────────────────┘
```

---

## 🤖 The 5 Agents

### 1. 🔒 Security Agent
Analyzes code through the lens of a senior application security engineer.

**Finds:**
- Hardcoded secrets, API keys, tokens, passwords
- SQL injection, XSS, command injection, SSRF, path traversal
- Authentication and authorization flaws
- Insecure password hashing (MD5, SHA1 without salt)
- Sensitive data exposure (PII in logs, passwords in API responses)
- Missing input validation at trust boundaries

### 2. ⚡ Performance Agent
Analyzes code through the lens of a senior performance engineer.

**Finds:**
- N+1 query patterns (database calls inside loops)
- Inefficient algorithms — O(n²) where O(n) is possible
- Memory leaks (unclosed resources, growing caches)
- Blocking I/O in async contexts
- Missing pagination for unbounded queries
- Unnecessary re-renders in frontend frameworks

### 3. ✨ Code Quality Agent
Analyzes code through the lens of a senior software engineer.

**Finds:**
- Unclear, misleading, or inconsistent naming
- DRY violations — duplicated logic that should be extracted
- Functions doing too many things, deeply nested logic
- Dead code — unused variables, unreachable branches
- Swallowed exceptions, missing error cases
- SOLID principle violations

### 4. 🧪 Test Coverage Agent
Analyzes code through the lens of a senior QA/test engineer.

**Finds:**
- New functions/endpoints with no corresponding tests
- Missing edge cases — boundaries, null inputs, error conditions
- Weak assertions (only checking status code, not response body)
- Flaky test patterns — time-dependent, order-dependent tests
- Missing regression tests for bug fixes
- Over-mocking that hides real bugs

### 5. 🧠 Meta-Agent (Synthesis Layer)
The most technically impressive part. Receives all 4 agent outputs and:
1. **Deduplicates** — merges findings flagged by multiple agents
2. **Prioritizes** — ranks by real-world business impact
3. **Calibrates** — resolves severity disagreements between agents
4. **Synthesizes** — writes a concise executive summary
5. **Recommends** — `approve`, `request_changes`, or `comment`

---

## 📊 Sample Review Results

The screenshots above show a review of a FastAPI authentication + calculations module. Here's the full breakdown:

| Agent | Score | Findings | Key Issues |
|---|---|---|---|
| 🔒 Security | 5/100 | 14 | 3× SQL injection, hardcoded JWT secret, MD5 hashing, broken auth |
| ⚡ Performance | 40/100 | 7 | N+1 in `/history` + `/users`, no pagination, inefficient aggregation |
| ✨ Code Quality | 20/100 | 25 | Single-letter vars, no 404 guard before delete, `None` return paths |
| 🧪 Test Coverage | 25/100 | 24 | No negative tests, no edge cases, status-code-only assertions |
| **🧠 Overall** | **10/100** | **70** | **Recommendation: ❌ REQUEST CHANGES** |

**Severity distribution across all agents:**
- 🔴 Security: 3 critical, 11 high
- 🟠 Performance: 5 high, 2 medium
- 🔴 Code Quality: 5 critical, 8 high, 6 medium, 6 low
- 🔴 Test Coverage: 3 critical, 6 high, 12 medium, 3 low

---

## 🛠️ Tech Stack

| Layer | Technology | Why |
|---|---|---|
| LLM | Google Gemini 2.0/2.5 Flash | Free tier, fast, structured output support |
| Structured Output | Gemini JSON schema mode | Enforces Pydantic-compatible output without hallucination |
| Orchestration | asyncio + asyncio.gather | True parallel execution of all 4 agents |
| Data Validation | Pydantic v2 | Type-safe schemas for all agent inputs/outputs |
| UI | Streamlit | Rapid deployment, session state, status containers |
| GitHub Integration | GitHub REST API v3 | Real PR diffs, not toy data |
| Observability | Custom trace dataclasses | Trace IDs, latency, severity distribution per agent |
| Deployment | Docker + HF Spaces | Anyone can try it, not just a local demo |

---

## 📁 Project Structure

```
multi-agent-code-review-system/
│
├── app.py                        # Streamlit entry point — UI, orchestration, session state
├── config.py                     # Pydantic settings (env vars, model config, limits)
├── requirements.txt              # Python dependencies
├── Dockerfile                    # HF Spaces deployment
├── .env.example                  # Template for required environment variables
│
├── schemas/
│   ├── review.py                 # Severity, AgentFinding, AgentReview, FinalReview
│   └── github.py                 # PRInfo, ChangedFile
│
├── agents/
│   ├── base.py                   # BaseAgent ABC — Gemini API call, structured output, retry logic
│   ├── security.py               # Secrets, injection, auth, crypto, PII
│   ├── performance.py            # N+1, memory leaks, O(n²), blocking I/O
│   ├── quality.py                # DRY, naming, complexity, SOLID, dead code
│   ├── test_coverage.py          # Untested paths, edge cases, assertion quality
│   ├── meta.py                   # Deduplication, prioritization, synthesis
│   └── runner.py                 # asyncio.gather orchestrator + sequential mode
│
├── github_client/
│   └── client.py                 # PR URL parsing, diff fetching, raw diff parsing
│
├── observability/
│   └── tracing.py                # ReviewTrace, AgentTrace, latency, severity tracking
│
├── ui/
│   ├── components.py             # Severity badges, score gauges, finding cards
│   └── render.py                 # Full dashboard renderer — tabs, charts, trace panel
│
├── tests/
│   ├── test_schemas.py           # Pydantic model validation tests
│   └── test_github_client.py     # URL parsing and diff parsing tests
│
└── Screenshots/                  # Demo screenshots of the system in action
```

---

## 🚀 Getting Started

### Prerequisites
- Python 3.11+
- A **free** Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey)
- A GitHub token (optional — only needed for private repos)

### 1. Clone and install

```bash
git clone https://github.com/yugpatill/multi-agent-code-review-system.git
cd multi-agent-code-review-system

python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env`:
```
GEMINI_API_KEY=your-gemini-api-key-here
GITHUB_TOKEN=your-github-token-here  # optional
```

### 3. Run the app

```bash
streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501) in your browser.

---

## 💡 How to Use

### Option A — GitHub PR URL
1. Enter your Gemini API key in the sidebar
2. Paste a GitHub PR URL: `https://github.com/owner/repo/pull/123`
3. Click **🚀 Run Review**

> For private repos, also enter your GitHub token in the sidebar.

### Option B — Paste a diff
1. Run `git diff HEAD~3 -- "*.py"` in your project directory
2. Copy the output
3. Select **Paste diff** mode in the app
4. Paste the diff and click **🚀 Run Review**

---

## ⚙️ Configuration Options

| Setting | Default | Description |
|---|---|---|
| Model | `gemini-2.0-flash` | Also supports `gemini-2.5-flash`, `gemini-1.5-flash`, `gemini-1.5-pro` |
| Parallel mode | Off | Enable for paid Gemini plans. Sequential mode (15s delays) works on the free tier |
| Max diff size | 100,000 chars | Large diffs are automatically truncated |
| Max files | 50 | Maximum number of changed files to analyze |

---

## 🔑 Getting a Free Gemini API Key

1. Go to [Google AI Studio](https://aistudio.google.com/apikey)
2. Sign in with your Google account
3. Click **Create API key**
4. Copy and paste it into the sidebar or `.env` file

**Free tier limits:** A few requests per minute, daily quota reset at midnight Pacific. Use sequential mode (default) to stay within limits.

---

## 🐳 Deploy to Hugging Face Spaces

1. Create a new Space at [huggingface.co/spaces](https://huggingface.co/spaces)
2. Select **Docker** as the Space SDK
3. Push this repo to the Space
4. Add your secrets in **Settings → Repository Secrets**:
   - `GEMINI_API_KEY`
   - `GITHUB_TOKEN` (optional)

The Dockerfile is already configured for HF Spaces (port 7860).

---

## 🔭 Observability

Every review run produces a full trace:

- **Trace ID** — unique UUID for each review (production-grade request tracing)
- **Per-agent latency** — bar chart showing how long each agent took
- **Severity distribution** — breakdown of critical/high/medium/low/info per agent
- **Error tracking** — if an agent fails, the error is captured and displayed without crashing the pipeline

Example trace from the demo:
```
Trace ID:     24b9b59e-e268-45b9-a456-1c021bab6530
Total Latency: 222,195ms (sequential free-tier mode)

Security:      18,472ms  │  14 findings (3 critical, 11 high)
Performance:   11,207ms  │  7 findings  (5 high, 2 medium)
Code Quality:  35,605ms  │  25 findings (5 critical, 8 high, 6 medium, 6 low)
Test Coverage: 27,591ms  │  24 findings (3 critical, 6 high, 12 medium, 3 low)
```

---

## 🧩 Key Engineering Decisions

### Why structured JSON output instead of free-form text?
Gemini's JSON schema mode forces the model to produce machine-parseable output. This eliminates the brittle regex/prompt-parsing that breaks production systems. Every finding has a guaranteed shape validated by Pydantic.

### Why a meta-agent instead of just aggregating findings?
Simple aggregation would produce 70 findings in a list — unusable. The meta-agent applies judgment: it deduplicates findings flagged by multiple agents, resolves severity disagreements, and surfaces only what matters most. This is the step that makes the output actually useful.

### Why sequential mode for the free tier?
The Gemini free tier rate-limits per minute per model. Running 4 agents simultaneously exhausts the quota instantly. Sequential mode with 15s delays between agents is slower (~4 minutes) but reliable. Parallel mode is available for paid plans.

### Why not LangChain?
Direct SDK usage keeps the dependency tree small and the debugging surface clear. The agent pattern here is simple: one prompt in, one structured response out. A framework adds abstraction without benefit.

---

## 🧪 Running Tests

```bash
source .venv/bin/activate
python -m pytest tests/ -v
```

```
tests/test_github_client.py::test_parse_pr_url_valid    PASSED
tests/test_github_client.py::test_parse_pr_url_invalid  PASSED
tests/test_github_client.py::test_parse_raw_diff        PASSED
tests/test_schemas.py::test_agent_finding_creation      PASSED
tests/test_schemas.py::test_agent_review_creation       PASSED
tests/test_schemas.py::test_final_review_creation       PASSED
tests/test_schemas.py::test_pr_info_creation            PASSED

7 passed in 0.20s
```

---

## 📈 Skills Demonstrated

| Skill | Implementation |
|---|---|
| **LLM orchestration** | 5 Gemini agents with distinct system prompts, structured output, and retry logic |
| **Async parallel systems** | `asyncio.gather` runs 4 agents concurrently; sequential fallback for rate limits |
| **Structured outputs** | Pydantic schemas enforce the contract between agents, meta-agent, and UI |
| **Real API integration** | GitHub REST API — fetches real PR diffs, not toy datasets |
| **Observability** | Trace IDs, per-agent latency, severity distribution dashboard |
| **Error resilience** | Agent failures are isolated; the pipeline continues with remaining agents |
| **End-to-end deployment** | Dockerized for HF Spaces — anyone can try it, not just a local demo |

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

Copyright (c) 2026 Yugandhar Patil
