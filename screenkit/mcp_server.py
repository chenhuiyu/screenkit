"""ScreenKit MCP server (stdio).

Exposes the ScreenKit tools over the Model Context Protocol so any MCP
client — Claude Desktop, an agent harness, the demo agent in
``screenkit/demo_server.py`` — can run evidence-based first-round
screening interviews.

Run:
    python -m screenkit.mcp_server

Add it to an MCP client config, e.g. Claude Desktop:
    {"mcpServers": {"screenkit": {"command": "python",
        "args": ["-m", "screenkit.mcp_server"],
        "cwd": "/path/to/agent-stack-48"}}}

Each tool handler has an explicit signature: FastMCP builds the tool's
input schema from it, so the schema the client sees matches what the
tool accepts.
"""

import json

from mcp.server.fastmcp import FastMCP

from . import tools

mcp = FastMCP("screenkit")


def _out(result):
    return json.dumps(result, ensure_ascii=False)


@mcp.tool(name="list_roles",
          description="List the roles a screen can be run for, with summaries.")
def list_roles() -> str:
    return _out(tools.list_roles())


@mcp.tool(name="get_role_detail",
          description="Full job description, rubric and questions for one role.")
def get_role_detail(role_id: str) -> str:
    return _out(tools.get_role_detail(role_id))


@mcp.tool(name="start_screen",
          description="Start a structured first-round screen for a candidate and role. Returns question 1.")
def start_screen(candidate_name: str, role_id: str) -> str:
    return _out(tools.start_screen(candidate_name, role_id))


@mcp.tool(name="submit_answer",
          description="Record a candidate answer verbatim. The interviewer may ask at most one adaptive follow-up per question; otherwise returns the next question or done.")
def submit_answer(screen_id: str, answer: str) -> str:
    return _out(tools.submit_answer(screen_id, answer))


@mcp.tool(name="score_screen",
          description="Score a finished screen 1-5 per rubric dimension with verbatim evidence, and return the summary (overall score, recommendation, strengths, risks, next-step questions).")
def score_screen(screen_id: str) -> str:
    return _out(tools.score_screen(screen_id))


@mcp.tool(name="get_screen",
          description="Read a screen's state, recorded answers and current question.")
def get_screen(screen_id: str) -> str:
    return _out(tools.get_screen(screen_id))


@mcp.tool(name="get_summary",
          description="Read a scored screen's summary.")
def get_summary(screen_id: str) -> str:
    return _out(tools.get_summary(screen_id))


@mcp.tool(name="list_screens",
          description="List all screens run on this server.")
def list_screens() -> str:
    return _out(tools.list_screens())


def main():
    mcp.run()


if __name__ == "__main__":
    main()
