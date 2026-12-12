"""LLM access for ScreenKit MCP.

Default path: Cohere ``command-a-03-2025`` through the registered
``custom.cohere`` connector, using exactly the same credential mechanism as
the connector's own helper (``cohere_chat.py``): the key lives in the
registered connection, this module only attaches the surrogate to a request
for the registered host ``api.cohere.com``. No key is ever read, logged,
or stored here.

Optional override (untested against real third-party keys): set
``SCREENKIT_LLM_BASE_URL`` + ``SCREENKIT_LLM_API_KEY`` +
``SCREENKIT_LLM_MODEL`` to point at any OpenAI-compatible chat endpoint
(e.g. Groq, OpenRouter). The override is only used when all three are set.

Test stub: ``SCREENKIT_LLM_STUB=1`` makes :func:`chat` return canned
JSON so the tool and MCP tests run with no network and no LLM spend.
The stub is never used by the demo server unless the variable is set.
"""

import json
import os
import sys
import urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")

DEFAULT_MODEL = os.environ.get("COHERE_MODEL", "command-a-03-2025")
COHERE_URL = "https://api.cohere.com/v2/chat"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")


def _post_json(url, body, headers):
    request = urllib.request.Request(
        url, data=json.dumps(body).encode(),
        headers=headers, method="POST",
    )
    with urllib.request.build_opener(NoRedirect()).open(request, timeout=90) as resp:
        return json.loads(resp.read().decode())


def _chat_cohere(messages, model):
    from dynamic_credentials import add_surrogate_to_request, read_json_response

    body = {"model": model, "messages": messages}
    request = urllib.request.Request(
        COHERE_URL, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"}, method="POST",
    )
    add_surrogate_to_request(request, "custom.cohere", allowed_hosts=["api.cohere.com"])
    with urllib.request.build_opener(NoRedirect()).open(request, timeout=90) as resp:
        data = read_json_response(resp)
    try:
        return data["message"]["content"][0]["text"]
    except Exception:
        return ""


def _chat_openai_compatible(messages, model, base_url, api_key):
    url = base_url.rstrip("/") + "/chat/completions"
    body = {"model": model, "messages": messages}
    data = _post_json(url, body, {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    })
    try:
        return data["choices"][0]["message"]["content"] or ""
    except Exception:
        return ""


_STUB_FOLLOWUP = json.dumps({
    "needed": False,
    "question": "",
    "reason": "stub: no follow-up",
})
_STUB_SCORES = json.dumps({
    "answers": [
        {"question_id": "q1_build_0_to_1",
         "scores": {"technical_depth": 4, "communication": 4},
         "evidence": "stub evidence q1"},
        {"question_id": "q2_retrieval",
         "scores": {"technical_depth": 3, "problem_solving": 3},
         "evidence": "stub evidence q2"},
        {"question_id": "q3_evals",
         "scores": {"technical_depth": 4, "problem_solving": 4},
         "evidence": "stub evidence q3"},
        {"question_id": "q4_production",
         "scores": {"problem_solving": 3, "communication": 3},
         "evidence": "stub evidence q4"},
        {"question_id": "q5_motivation",
         "scores": {"motivation_fit": 4},
         "evidence": "stub evidence q5"},
    ],
})


def _stub_reply(messages):
    text = " ".join(m.get("content", "") for m in messages)
    # Check scorer first: the rubric text itself mentions "follow-up".
    if "hiring-panel scorer" in text.lower():
        return _STUB_SCORES
    return _STUB_FOLLOWUP


def chat(messages, model=None):
    """One chat completion; returns the assistant's text ('' on failure).

    ``messages`` is a list of {"role": ..., "content": ...} dicts.
    """
    if os.environ.get("SCREENKIT_LLM_STUB") == "1":
        return _stub_reply(messages)
    base_url = os.environ.get("SCREENKIT_LLM_BASE_URL")
    api_key = os.environ.get("SCREENKIT_LLM_API_KEY")
    override_model = os.environ.get("SCREENKIT_LLM_MODEL")
    if base_url and api_key and override_model:
        return _chat_openai_compatible(messages, override_model, base_url, api_key)
    return _chat_cohere(messages, model or DEFAULT_MODEL)


def chat_json(messages, model=None):
    """Like :func:`chat` but parses the reply as JSON.

    Strips Markdown code fences first. Returns (parsed, raw_text);
    parsed is None when the reply is not valid JSON.
    """
    raw = chat(messages, model=model)
    text = raw.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    try:
        return json.loads(text), raw
    except Exception:
        return None, raw
