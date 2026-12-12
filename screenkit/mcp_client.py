"""Minimal async MCP client for the ScreenKit demo server.

Spawns ``python -m screenkit.mcp_server`` over stdio and talks to it with
the official MCP Python SDK. The SDK's stdio client only inherits a
small environment whitelist, so this module forwards the variables the
server needs explicitly — including the sandbox egress proxy variables,
without which the server's Cohere calls cannot reach api.cohere.com.
No credentials are ever passed here: the server attaches the Cohere
credential itself through the registered connector.
"""

import asyncio
import json
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Variables the spawned server needs. Proxy vars are the sandbox's own
# egress config (already present in this process); SCREENKIT_* are ours.
FORWARDED_ENV = (
    "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY",
    "http_proxy", "https_proxy", "no_proxy",
    "SCREENKIT_DATA_DIR", "SCREENKIT_LLM_STUB",
    "SCREENKIT_LLM_BASE_URL", "SCREENKIT_LLM_API_KEY",
    "SCREENKIT_LLM_MODEL", "COHERE_MODEL",
)


def _server_env(extra=None):
    env = {}
    for key in FORWARDED_ENV:
        if key in os.environ:
            env[key] = os.environ[key]
    if extra:
        env.update(extra)
    return env


def _text(result):
    parts = []
    for c in result.content:
        if getattr(c, "type", None) == "text":
            parts.append(c.text)
    return "\n".join(parts)


class MCPClient:
    """One MCP session to the ScreenKit server, owned by an event loop."""

    def __init__(self, repo_root):
        self._repo_root = repo_root
        self._stack = None
        self._session = None
        self.tool_calls = []  # [{ts, tool, args, ms, ok}] for the demo UI

    async def start(self):
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "screenkit.mcp_server"],
            cwd=self._repo_root,
            env=_server_env(),
        )
        self._stack = stdio_client(params)
        read, write = await self._stack.__aenter__()
        self._session = ClientSession(read, write)
        await self._session.__aenter__()
        await self._session.initialize()

    async def close(self):
        try:
            if self._session is not None:
                await self._session.__aexit__(None, None, None)
        finally:
            if self._stack is not None:
                await self._stack.__aexit__(None, None, None)

    async def list_tools(self):
        result = await self._session.list_tools()
        return [{"name": t.name, "description": t.description,
                 "input_schema": t.inputSchema} for t in result.tools]

    async def call_tool(self, name, arguments):
        import time
        started = time.monotonic()
        result = await self._session.call_tool(name, arguments or {})
        ms = int((time.monotonic() - started) * 1000)
        text = _text(result)
        ok = not result.isError
        self.tool_calls.append({
            "tool": name,
            "arguments": arguments or {},
            "ms": ms,
            "ok": ok,
        })
        try:
            return json.loads(text)
        except Exception:
            return {"error": "tool returned non-JSON text", "text": text[:500],
                    "is_error": True}
