# ScreenKit MCP

Give any AI agent a first-round interviewer: an MCP toolkit that runs
structured screening interviews, scores them against a rubric, and
returns an evidence-backed summary.

Built for **Agent Stack 48** (lablab.ai, Dec 11–13 2026) — **Track 2:
Tools & Toolkits for AI Agents (including MCP servers)**.

Aster Labs is a fictional company; every role, candidate and screen here
is mock data. No real hiring happens on this site.

## The problem

A human phone screen takes ~30 minutes of recruiter time, and most
candidates are a quick no. The existing ways to automate it are either a
black-box chatbot that returns a vibe, or a bespoke integration per
hiring tool. What is missing is a *toolkit*: a standard interface any
agent can call to run a screen the same way every time, with scores a
human can audit.

## What it is

An MCP server exposing 8 tools. Any MCP client — Claude Desktop, an
agent harness, or the demo agent in this repo — can:

1. `list_roles` / `get_role_detail` — read the roles, job descriptions,
   rubric and questions.
2. `start_screen` — start a structured screen for a candidate + role;
   returns question 1.
3. `submit_answer` — record an answer verbatim. The interviewer (real
   LLM) may ask at most one adaptive follow-up per question: a vague
   answer gets a simpler rephrase, a strong answer a harder probe.
4. `score_screen` — score the finished screen 1–5 per rubric dimension
   (technical depth, problem-solving, communication, motivation) with
   verbatim evidence quotes, and return the summary: overall score,
   recommendation (Strong yes / Yes / No), strengths, risks, and three
   next-step questions for the human interviewer aimed at the weakest
   dimension.

The interview flow is a deterministic state machine, so the screen always
asks the same questions in the same order — the LLM phrases follow-ups
and scores, it never decides the structure. Scores are never revealed to
the candidate during the screen.

## How it works

```
Claude Desktop / agent harness ──┐
Demo agent (web UI + HTTP API) ──┼── MCP (stdio, JSON-RPC) ──► screenkit/mcp_server.py
                                 │        ├── screenkit/tools.py   (tool logic, state machine)
                                 │        ├── screenkit/scoring.py (pure scoring rules)
                                 │        └── screenkit/llm.py     (Cohere via connector)
```

- **LLM:** Cohere `command-a-03-2025` through the registered
  `custom.cohere` connector. The key lives in the connection; this repo
  only attaches the credential surrogate to requests for
  `api.cohere.com`, exactly like the connector's own helper. No key is
  ever in the repo, in an env var, or in a log.
- **Failure honesty:** if the LLM errors, `submit_answer` skips the
  follow-up and `score_screen` falls back to neutral 3s labelled
  `heuristic-fallback` — a screen is never left unscored, and the
  fallback is disclosed on the summary.
- **One-click demo:** the web UI runs a full screen with a fictional
  persona (strong / average / weak) through the real MCP tools, and
  shows the live tool-call log next to the chat.

## Run it locally

```shell
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Demo (web UI at http://localhost:8080/ — interview chat, one-click
# demo personas, live MCP tool-call log, scored summary):
python -m screenkit.demo_server

# MCP server only (stdio — for Claude Desktop or any MCP client):
python -m screenkit.mcp_server
```

Claude Desktop config:

```json
{"mcpServers": {"screenkit": {"command": "python",
  "args": ["-m", "screenkit.mcp_server"],
  "cwd": "/path/to/agent-stack-48"}}}
```

Notes:
- The Cohere calls need the `custom.cohere` connector credential
  mechanism (`/opt/muse/skills/custom-connector-setup/bin/`). Without
  it, the server still runs: follow-ups are skipped and scoring falls
  back to neutral 3s, clearly labelled.
- `SCREENKIT_LLM_STUB=1` runs everything with canned LLM replies
  (no network, no spend) — used by the tests.
- Optional: point at any OpenAI-compatible endpoint with
  `SCREENKIT_LLM_BASE_URL` + `SCREENKIT_LLM_API_KEY` +
  `SCREENKIT_LLM_MODEL` (untested against real third-party keys).
- Screens are stored in `./data/` as JSON (one file per screen);
  set `SCREENKIT_DATA_DIR` to change it, or leave it unset for
  in-memory-only storage in tests.

## Tests and evals

```shell
SCREENKIT_LLM_STUB=1 python -m pytest tests/ -q   # 13 tests, no LLM spend
python evals/run_evals.py                            # 3 personas, real LLM
```

Evals (live, 2026-12-11, Cohere command-a-03-2025): strong 5.0 Strong
yes, average 3.1 Yes, weak 1.1 No — the scorer separates the three
fictional personas cleanly. Details in `evals/RESULTS.md`.

## What this builds on

The structured screen, rubric and question bank follow the interview
flow Huiyu Chen built for FirstCall (Twilio Voice AI Hackathon) and
ScreenRoom (Open Agentic Web Challenge): same 4+1 question shape, same
per-dimension rubric, same rule that scores cite verbatim evidence.
ScreenKit is a distinct project: the interviewer is now a reusable MCP
toolkit any agent can call, instead of a feature inside one website.

## Limits

- The demo server binds `127.0.0.1` only; put it behind a tunnel for
  remote judging.
- The MCP server holds screen state in-process (plus JSON snapshots in
  `./data/`); restart with an empty data dir to reset.
- Cohere trial key: 1,000 calls/month, 20/minute — a full screen costs
  roughly 6–11 calls.
