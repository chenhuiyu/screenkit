"""End-to-end test of the MCP server over stdio with the stubbed LLM.

Spawns `python -m screenkit.mcp_server` as a subprocess and talks to it
through the official MCP Python SDK client — the same protocol any MCP
client (Claude Desktop, an agent harness) would use.

Run: SCREENKIT_LLM_STUB=1 python tests/test_mcp.py
(or under pytest; the test function is sync and drives asyncio itself.)
"""

import asyncio
import json
import os
import sys
import tempfile

os.environ["SCREENKIT_LLM_STUB"] = "1"
os.environ.setdefault("SCREENKIT_DATA_DIR", tempfile.mkdtemp(prefix="screenkit-test-"))

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def _text(result):
    """Extract the text payload from a CallToolResult."""
    parts = []
    for c in result.content:
        if c.type == "text":
            parts.append(c.text)
    return "\n".join(parts)


async def _run_flow():
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "screenkit.mcp_server"],
        cwd=repo,
        # The MCP SDK's stdio client only inherits a small env whitelist,
        # so pass through what the server needs explicitly.
        env={"SCREENKIT_LLM_STUB": "1",
             "SCREENKIT_DATA_DIR": os.environ.get(
                 "SCREENKIT_DATA_DIR", tempfile.mkdtemp(prefix="screenkit-test-"))},
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            names = sorted(t.name for t in tools.tools)
            assert names == ["get_role_detail", "get_screen", "get_summary",
                             "list_roles", "list_screens", "score_screen",
                             "start_screen", "submit_answer"], names

            roles = json.loads(_text(await session.call_tool(
                "list_roles", {})))
            assert len(roles["roles"]) == 2

            started = json.loads(_text(await session.call_tool(
                "start_screen",
                {"candidate_name": "MCP Demo",
                 "role_id": "applied-ai-engineer"})))
            assert started["status"] == "in_progress"
            sid = started["screen_id"]

            for i in range(5):
                out = json.loads(_text(await session.call_tool(
                    "submit_answer",
                    {"screen_id": sid,
                     "answer": f"answer {i} with concrete detail"})))
                assert out["status"] in ("in_progress", "done"), out

            scored = json.loads(_text(await session.call_tool(
                "score_screen", {"screen_id": sid})))
            assert scored["status"] == "scored", scored
            assert scored["summary"]["recommendation"] in (
                "Strong yes", "Yes", "No")
            return scored["summary"]


def test_mcp_stdio_flow():
    summary = asyncio.run(_run_flow())
    assert summary["overall_score"] >= 1.0


if __name__ == "__main__":
    s = asyncio.run(_run_flow())
    print(json.dumps(s, indent=2, ensure_ascii=False))
    print("MCP stdio flow OK")
