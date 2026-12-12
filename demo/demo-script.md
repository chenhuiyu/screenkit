# ScreenKit MCP — demo script (< 3 min video)

## Setup (before recording)

1. `python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
2. `python -m screenkit.demo_server` → open http://localhost:8080/
3. Keep the terminal visible in a corner so the MCP server startup line shows.

## Shot list

| # | Time | What to show | What to say |
|---|------|--------------|-------------|
| 1 | 0:00–0:20 | Landing page: title, track badge, tool list on the right. | "ScreenKit MCP gives any AI agent a first-round interviewer — eight MCP tools, one structured screen." |
| 2 | 0:20–0:50 | Click **Strong candidate** (one-click demo). Chat fills with questions and answers; the MCP tool-call log on the right grows: `start_screen`, `submit_answer`… | "The demo agent drives the whole screen through the MCP tools — it never touches interview state directly. Watch the tool log." |
| 3 | 0:50–1:20 | A follow-up appears in the chat (yellow bubble). Point at it. | "The interviewer asked one adaptive follow-up — the strong answer earned a harder probe. Max one per question." |
| 4 | 1:20–2:00 | Summary card appears: 5.0 / Strong yes, dimension bars, strengths/risks, next-step questions. | "Scored against the rubric with verbatim evidence. Strong yes — and the evals show the same scorer gives an average candidate 3.1 and a weak one 1.1." |
| 5 | 2:00–2:30 | Click **Weak candidate**, fast-forward to its summary (1.1 / No). | "Same flow, same rubric, very different result. That separation is the point." |
| 6 | 2:30–2:50 | Terminal: `python -m screenkit.mcp_server`, plus the Claude Desktop config snippet in the README. | "Any MCP client can use it — Claude Desktop, an agent harness, anything that speaks MCP over stdio." |

## If recording live is awkward

Use the stub mode (`SCREENKIT_LLM_STUB=1`) for the video: same screens,
same tool calls, no waiting on the LLM and no spend. Say so on screen —
the evals in `evals/RESULTS.md` are the live-LLM numbers.

## Screenshots to take (if no video)

1. Landing page with the tool list.
2. Mid-screen chat with a follow-up bubble + tool log.
3. Strong summary (5.0 / Strong yes).
4. Weak summary (1.1 / No).
5. Terminal showing `python -m screenkit.mcp_server` running.
