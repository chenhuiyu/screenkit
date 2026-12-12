# ScreenKit MCP — lablab Agent Stack 48 submission draft

Copy-paste starting point for the lablab project page. Swap in the real
demo video link + repo URL at submit time. Submission closes
Sun Dec 13, 2026 23:00 SGT.

## Title

ScreenKit MCP — give any AI agent a first-round interviewer

## Tagline

Eight MCP tools that run a structured screening interview, score it
against a rubric, and hand the hiring manager an evidence-backed summary.

## Description

**The problem.** A human phone screen takes ~30 minutes of recruiter
time, and most candidates are a quick no. The ways to automate it today
are a black-box chatbot that returns a vibe, or a bespoke integration
per hiring tool. What is missing is a toolkit: a standard interface any
agent can call to run a screen the same way every time, with scores a
human can audit.

**What ScreenKit does.** It is an MCP server with eight tools. Any MCP
client can list roles, start a structured first-round screen, record
answers verbatim, and get back a scored summary. The screen asks four
core questions plus a closing motivation question, in the same order
every time — a deterministic state machine, not a free-form chat. The
LLM may ask at most one adaptive follow-up per question: a vague answer
earns a simpler rephrase, a strong answer a harder probe. At the end,
the scorer rates each answer 1–5 per rubric dimension (technical depth,
problem-solving, communication, motivation) and returns an overall
score, a recommendation (Strong yes / Yes / No), strengths, risks,
verbatim evidence quotes, and three next-step questions for the human
interviewer aimed at the weakest dimension. Scores are never shown to
the candidate during the screen.

**How it is built.** Python + the official MCP Python SDK (FastMCP,
stdio transport). The demo agent in this repo is a thin client: a web
chat UI whose backend forwards every step as an MCP tool call, and the
UI shows the live tool-call log next to the conversation, so judges can
watch the agent use the toolkit. Cohere `command-a-03-2025` drives
follow-ups and scoring; the credential lives in the registered
connector and is never in the repo. If the LLM errors, the tools
degrade honestly — no follow-up, neutral 3s labelled
`heuristic-fallback` — so a screen is never left unscored.

**Why trust the scores?** Evals in the repo (`evals/run_evals.py`)
run three fictional personas through the same flow with the real LLM:
strong 5.0 Strong yes, average 3.1 Yes, weak 1.1 No. What separates
them is numbers and trade-offs in every answer, not vocabulary — and
the strong persona drew four adaptive follow-ups while the weak
persona's vague answers scored 1–1.5 instead of being rounded up.

**Who pays.** Recruiting teams and startups hiring engineers, and any
team building hiring agents that need a first-round screen they can
call as a tool instead of rebuilding one.

## Tracks

Track 2: Tools & Toolkits for AI Agents (MCP servers, APIs).

## Built with

Python, MCP Python SDK (FastMCP, stdio), Cohere (command-a-03-2025),
vanilla JS demo UI.

## Try it out

```shell
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m screenkit.demo_server   # http://localhost:8080/
```

Pick a role, type answers in the chat — or hit one-click demo
(strong / average / weak persona) to watch a full screen run through
the MCP tools with the live tool-call log. Or add the server to
Claude Desktop: `python -m screenkit.mcp_server` (stdio).

## Submission checklist

- [x] Demo video < 3 min: `demo/demo-video.mp4` (37.8s, 1280x900) + 3 screenshots in `demo/screenshots/` (landing, strong 5.0, weak 1.0)
- [x] Public GitHub repo, MIT license, no secrets, no real candidate PII — repo is git-initialized and committed locally in `~/workspace/agent-stack-48/`; push to GitHub before submitting (see README)
- [ ] Submit before Sun Dec 13, 2026 23:00 SGT on lablab
- [ ] lablab project page: title, tagline, description above, repo link, demo link
