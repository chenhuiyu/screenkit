"""Demo web server for ScreenKit MCP.

Serves the demo UI (``web/``) and a small JSON API. Every API call is
served by the ScreenKit MCP server over the real MCP protocol: this
process owns an MCP client session in a background thread and forwards
each request as a tool call, so the tool-call log the UI shows is the
actual traffic between the demo agent and the MCP server.

Run:
    python -m screenkit.demo_server [--port 8080]
Then open http://localhost:8080/.

The MCP server subprocess inherits the proxy variables it needs through
``screenkit.mcp_client``; the Cohere credential is attached by the
server process itself via the registered connector, never here.
"""

import argparse
import asyncio
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB_DIR = os.path.join(REPO_ROOT, "web")

from .mcp_client import MCPClient  # noqa: E402
from . import llm  # noqa: E402

_client = None
_loop = None


def run_coro(coro, timeout=120):
    """Run a coroutine on the MCP client's loop thread and return its result."""
    fut = asyncio.run_coroutine_threadsafe(coro, _loop)
    return fut.result(timeout=timeout)


def _json(handler, obj, status=200):
    body = json.dumps(obj, ensure_ascii=False).encode()
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def _read_json(handler):
    length = int(handler.headers.get("Content-Length") or 0)
    if not length:
        return {}
    try:
        return json.loads(handler.rfile.read(length).decode())
    except Exception:
        return {}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep the console quiet
        pass

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/api/health":
            return _json(self, {
                "ok": True,
                "llm": ("stub" if os.environ.get("SCREENKIT_LLM_STUB") == "1"
                        else f"cohere:{llm.DEFAULT_MODEL}"),
                "tool_calls": len(_client.tool_calls),
            })
        if path == "/api/roles":
            return _json(self, run_coro(_client.call_tool("list_roles", {})))
        if path == "/api/tools":
            return _json(self, {"tools": run_coro(_client.list_tools())})
        if path == "/api/tool-log":
            return _json(self, {"tool_calls": _client.tool_calls[-50:]})
        if path.startswith("/api/screens/"):
            screen_id = path.split("/")[3]
            return _json(self, run_coro(
                _client.call_tool("get_screen", {"screen_id": screen_id})))
        self._serve_static(path)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        body = _read_json(self)
        if path == "/api/screens":
            return _json(self, run_coro(_client.call_tool("start_screen", {
                "candidate_name": body.get("candidate_name", "Demo candidate"),
                "role_id": body.get("role_id", "applied-ai-engineer"),
            })))
        if path.startswith("/api/screens/") and path.endswith("/answers"):
            screen_id = path.split("/")[3]
            return _json(self, run_coro(_client.call_tool("submit_answer", {
                "screen_id": screen_id, "answer": body.get("answer", ""),
            }), timeout=120))
        if path.startswith("/api/screens/") and path.endswith("/score"):
            screen_id = path.split("/")[3]
            return _json(self, run_coro(_client.call_tool("score_screen", {
                "screen_id": screen_id}), timeout=180))
        if path == "/api/demo/run":
            return _json(self, self._run_demo(body))
        return _json(self, {"error": f"unknown route: {path}"}, status=404)

    def _run_demo(self, body):
        """Run a full scripted screen through the MCP tools with a persona's
        canned answers, and return the transcript plus the summary.

        Follow-ups consume extra answers: main questions use the persona's
        per-question answers in order, follow-ups use the persona's
        per-question follow-up answers (or a generic one). Loops until the
        screen reports done, capped at 12 sends.
        """
        from evals.personas import PERSONAS
        persona = PERSONAS.get(body.get("persona", "strong"))
        role_id = body.get("role_id", "applied-ai-engineer")
        started = run_coro(_client.call_tool("start_screen", {
            "candidate_name": persona["name"], "role_id": role_id}))
        if "error" in started:
            return started
        screen_id = started["screen_id"]
        transcript = []
        answers = persona["answers"].get(role_id) or persona["answers"]["applied-ai-engineer"]
        followups = (persona.get("followups", {}).get(role_id)
                     or persona.get("followups", {}).get("applied-ai-engineer")
                     or {})
        generic_followup = persona.get("generic_followup", "")
        qi = 0  # index into main-question answers
        sends = 0
        while sends < 12:
            cur = run_coro(_client.call_tool("get_screen", {
                "screen_id": screen_id}), timeout=60)
            prompt = (cur.get("screen") or {}).get("current_prompt") or {}
            if not prompt:
                break
            if prompt.get("followup"):
                answer = followups.get(prompt["question_id"]) or generic_followup
            else:
                if qi >= len(answers):
                    break
                answer = answers[qi]
                qi += 1
            out = run_coro(_client.call_tool("submit_answer", {
                "screen_id": screen_id, "answer": answer}), timeout=120)
            sends += 1
            transcript.append({"answer": answer, "tool_result": out})
            if out.get("status") == "done":
                break
            if "error" in out:
                break
        scored = run_coro(_client.call_tool("score_screen", {
            "screen_id": screen_id}), timeout=180)
        return {"screen_id": screen_id, "persona": persona["name"],
                "transcript": transcript, "scored": scored,
                "tool_calls": _client.tool_calls[-40:]}

    def _serve_static(self, path):
        if path in ("/", ""):
            path = "/index.html"
        rel = path.lstrip("/")
        if ".." in rel:
            return _json(self, {"error": "not found"}, status=404)
        full = os.path.join(WEB_DIR, rel)
        if not os.path.isfile(full):
            return _json(self, {"error": "not found"}, status=404)
        ctype = ("text/html" if full.endswith(".html") else
                 "application/javascript" if full.endswith(".js") else
                 "text/css" if full.endswith(".css") else
                 "application/json" if full.endswith(".json") else
                 "application/octet-stream")
        with open(full, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main():
    global _client, _loop
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int,
                    default=int(os.environ.get("SCREENKIT_PORT", "8080")))
    args = ap.parse_args()

    _loop = asyncio.new_event_loop()
    _client = MCPClient(REPO_ROOT)

    def _loop_thread():
        asyncio.set_event_loop(_loop)
        _loop.run_forever()

    threading.Thread(target=_loop_thread, daemon=True).start()
    run_coro(_client.start(), timeout=30)
    print(f"ScreenKit demo at http://localhost:{args.port}/ "
          f"(MCP server running, llm={'stub' if os.environ.get('SCREENKIT_LLM_STUB') == '1' else llm.DEFAULT_MODEL})")
    try:
        ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()
    finally:
        run_coro(_client.close(), timeout=10)


if __name__ == "__main__":
    main()
