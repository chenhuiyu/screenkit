"""Core tool implementations for ScreenKit MCP.

These are the functions the MCP server exposes as tools. The demo agent
calls the same functions through the MCP protocol (stdio), so what the
judges see in the demo is exactly what any MCP client gets.

Every tool returns a plain JSON-able dict. LLM calls (follow-up decision
and scoring) go through :mod:`screenkit.llm` (Cohere via the registered
connector). On any LLM failure the tools degrade honestly: no follow-up,
and scores fall back to neutral 3s labelled ``heuristic-fallback`` —
a screen is never left unscored because the LLM errored.
"""

import json
import os

from . import data as seed
from . import llm, scoring
from .store import ScreenStore

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.environ.get("SCREENKIT_DATA_DIR") or os.path.join(_REPO_ROOT, "data")

STORE = ScreenStore(DATA_DIR)

LLM_SCORED_BY = "llm-rubric"
HEURISTIC_SCORED_BY = "heuristic-fallback"


# ---------------------------------------------------------------- tools

def list_roles():
    return {"company": seed.COMPANY, "company_note": seed.COMPANY_NOTE,
            "roles": [{k: r[k] for k in ("id", "title", "team", "location", "summary")}
                      for r in seed.ROLES]}


def get_role_detail(role_id):
    role = seed.get_role(role_id)
    if not role:
        return {"error": f"unknown role: {role_id}",
                "known_roles": [r["id"] for r in seed.ROLES]}
    return {"role": role, "rubric": seed.RUBRIC,
            "time_budget_minutes": seed.TIME_BUDGET_MINUTES,
            "max_followups_per_question": seed.MAX_FOLLOWUPS_PER_QUESTION}


def start_screen(candidate_name, role_id, store=STORE):
    role = seed.get_role(role_id)
    if not role:
        return {"error": f"unknown role: {role_id}",
                "known_roles": [r["id"] for r in seed.ROLES]}
    screen = store.create(candidate_name or "Demo candidate", role)
    first = seed.all_questions(role)[0]
    screen["current_prompt"] = {"question_id": first["id"], "text": first["text"],
                                "followup": False}
    store.update(screen)
    return {"screen_id": screen["screen_id"],
            "candidate_name": screen["candidate_name"],
            "role_id": role["id"], "role_title": role["title"],
            "status": screen["status"],
            "question": screen["current_prompt"],
            "question_number": 1,
            "total_questions": len(seed.all_questions(role))}


def _decide_followup(role, question, answer):
    """Ask the LLM whether this answer deserves one follow-up.

    Returns {"needed": bool, "question": str, "reason": str}.
    Never raises: on any LLM or parse failure, no follow-up.
    """
    system = (
        "You are a first-round interviewer running a structured screen. "
        "Decide whether the candidate's answer needs exactly one follow-up "
        "question. Reply with JSON only: "
        '{"needed": true/false, "question": "...", "reason": "..."}. '
        "Ask a follow-up when the answer is vague, one-word, or dodges the "
        "question (rephrase it more simply), or when the answer is strong "
        "and specific (probe it harder). Otherwise reply needed=false. "
        "Keep the follow-up to one sentence."
    )
    user = (f"Role: {role['title']}\nQuestion: {question['text']}\n"
            f"Answer: {answer}\n\nReply with JSON only.")
    try:
        parsed, _raw = llm.chat_json(
            [{"role": "system", "content": system},
             {"role": "user", "content": user}])
        if isinstance(parsed, dict) and isinstance(parsed.get("needed"), bool):
            return {"needed": parsed["needed"],
                    "question": str(parsed.get("question") or ""),
                    "reason": str(parsed.get("reason") or "")}
    except Exception:
        pass
    return {"needed": False, "question": "",
            "reason": "follow-up skipped (LLM error)"}


def submit_answer(screen_id, answer, store=STORE):
    screen = store.get(screen_id)
    if not screen:
        return {"error": f"unknown screen: {screen_id}"}
    if screen["status"] != "in_progress":
        return {"error": f"screen is {screen['status']}, not in_progress",
                "screen_id": screen_id}
    prompt = screen.get("current_prompt")
    if not prompt:
        return {"error": "no current question", "screen_id": screen_id}
    if not (answer or "").strip():
        return {"error": "answer is empty", "screen_id": screen_id}

    role = seed.get_role(screen["role_id"])
    questions = seed.all_questions(role)
    screen["answers"].append({"question_id": prompt["question_id"],
                              "transcript": answer.strip(),
                              "followup": bool(prompt.get("followup"))})
    store.log_tool(screen_id, "submit_answer")

    # One follow-up at most per question, and never after the closing question.
    is_closing = prompt["question_id"] == questions[-1]["id"]
    already_followed = screen["followups_used"].get(prompt["question_id"], 0) >= 1
    if not prompt.get("followup") and not is_closing and not already_followed:
        decision = _decide_followup(role, prompt, answer.strip())
        if decision["needed"] and decision["question"]:
            screen["followups_used"][prompt["question_id"]] = 1
            screen["current_prompt"] = {"question_id": prompt["question_id"],
                                        "text": decision["question"],
                                        "followup": True}
            store.update(screen)
            return {"screen_id": screen_id, "status": "in_progress",
                    "recorded": {"question_id": prompt["question_id"],
                                 "transcript": answer.strip()},
                    "followup": {"question": decision["question"],
                                 "reason": decision["reason"]},
                    "question": screen["current_prompt"],
                    "question_number": screen["question_index"] + 1,
                    "total_questions": len(questions)}

    # Move to the next question, or finish.
    screen["question_index"] += 1
    if screen["question_index"] >= len(questions):
        screen["status"] = "done"
        screen["current_prompt"] = None
        store.update(screen)
        return {"screen_id": screen_id, "status": "done",
                "recorded": {"question_id": prompt["question_id"],
                             "transcript": answer.strip()},
                "message": "Screen complete. Call score_screen to score it."}
    nxt = questions[screen["question_index"]]
    screen["current_prompt"] = {"question_id": nxt["id"], "text": nxt["text"],
                                "followup": False}
    store.update(screen)
    return {"screen_id": screen_id, "status": "in_progress",
            "recorded": {"question_id": prompt["question_id"],
                         "transcript": answer.strip()},
            "question": screen["current_prompt"],
            "question_number": screen["question_index"] + 1,
            "total_questions": len(questions)}


def _score_with_llm(role, screen):
    """Score every recorded answer with the LLM. Returns (scores, evidence,
    scored_by, note). ``scores`` is a list aligned with screen answers of
    {dimension: 1-5} dicts."""
    qmap = seed.question_dimension_map(role)
    lines = []
    for ans in screen["answers"]:
        qid = ans["question_id"].split(":")[0]
        dims = qmap.get(qid, [])
        lines.append(f"- {qid} (dimensions: {', '.join(dims)}): {ans['transcript']}")
    system = (
        "You are a hiring-panel scorer. Score each answer 1-5 per listed "
        "rubric dimension using this rubric:\n"
        + "\n".join(
            f"{d['id']} ({d['name']}): {d['what_it_measures']} "
            f"1={d['levels']['1']} 3={d['levels']['3']} 5={d['levels']['5']}"
            for d in seed.RUBRIC["dimensions"])
        + "\nReply with JSON only: {\"answers\": [{\"question_id\": \"...\", "
          "\"scores\": {\"dimension_id\": 1-5}, "
          "\"evidence\": \"short verbatim quote from the answer\"}]}. "
          "Score what the candidate actually said, not what they might know. "
          "Use the full 1-5 range; a vague answer is a 1 or 2, not a 3."
    )
    user = ("Role: " + role["title"] + "\nAnswers:\n" + "\n".join(lines)
            + "\n\nReply with JSON only.")
    parsed, _raw = llm.chat_json(
        [{"role": "system", "content": system},
         {"role": "user", "content": user}])
    if isinstance(parsed, dict) and isinstance(parsed.get("answers"), list):
        by_q = {}
        for item in parsed["answers"]:
            qid = str(item.get("question_id", "")).split(":")[0]
            scores = {k: scoring.clamp_score(v)
                      for k, v in (item.get("scores") or {}).items()}
            by_q[qid] = (scores, str(item.get("evidence") or ""))
        out, evidence = [], {}
        for ans in screen["answers"]:
            qid = ans["question_id"].split(":")[0]
            s, ev = by_q.get(qid, ({}, ""))
            out.append(s)
            evidence[qid] = ev
        return out, evidence, LLM_SCORED_BY, (
            f"LLM rubric score — scored by {llm.DEFAULT_MODEL} against the "
            "published rubric, with evidence quoted from the answers. "
            "Not a hiring decision.")
    raise ValueError("LLM scoring reply was not valid JSON")


def score_screen(screen_id, store=STORE):
    screen = store.get(screen_id)
    if not screen:
        return {"error": f"unknown screen: {screen_id}"}
    if screen["status"] == "in_progress":
        return {"error": "screen is not finished yet; answer all questions first",
                "screen_id": screen_id, "status": screen["status"]}
    if screen.get("summary"):
        return {"screen_id": screen_id, "status": screen["status"],
                "summary": screen["summary"], "cached": True}
    role = seed.get_role(screen["role_id"])
    try:
        scores, _evidence, scored_by, note = _score_with_llm(role, screen)
    except Exception as exc:  # honest degradation, never leave unscored
        scores = [{} for _ in screen["answers"]]
        scored_by, note = HEURISTIC_SCORED_BY, (
            f"LLM scoring failed ({exc}); neutral 3s used so the screen is "
            "still summarised. Re-run scoring when the LLM is available.")
    summary = scoring.build_summary(
        screen["answers"], scores,
        candidate_name=screen["candidate_name"], role_id=role["id"],
        role_title=role["title"], screen_id=screen_id,
        scored_by=scored_by, note=note)
    summary["next_step_questions"] = scoring.next_step_questions(
        summary["dimension_scores"])
    screen["summary"] = summary
    screen["status"] = "scored"
    store.log_tool(screen_id, "score_screen")
    store.update(screen)
    return {"screen_id": screen_id, "status": "scored", "summary": summary}


def get_screen(screen_id, store=STORE):
    screen = store.get(screen_id)
    if not screen:
        return {"error": f"unknown screen: {screen_id}"}
    return {"screen": screen}


def get_summary(screen_id, store=STORE):
    screen = store.get(screen_id)
    if not screen:
        return {"error": f"unknown screen: {screen_id}"}
    if not screen.get("summary"):
        return {"error": "screen has no summary yet; call score_screen first",
                "screen_id": screen_id, "status": screen["status"]}
    return {"screen_id": screen_id, "summary": screen["summary"]}


def list_screens(store=STORE):
    screens = store.list()
    return {"screens": [
        {k: s[k] for k in ("screen_id", "candidate_name", "role_id",
                           "role_title", "status", "created_at")
         if k in s} for s in screens]}


# Tool specs shared by the MCP server and the demo UI.
TOOL_SPECS = [
    {"name": "list_roles",
     "description": "List the roles a screen can be run for, with summaries.",
     "input_schema": {"type": "object", "properties": {}, "required": []}},
    {"name": "get_role_detail",
     "description": "Full job description, rubric and questions for one role.",
     "input_schema": {"type": "object",
                      "properties": {"role_id": {"type": "string"}},
                      "required": ["role_id"]}},
    {"name": "start_screen",
     "description": "Start a structured first-round screen for a candidate and role. Returns question 1.",
     "input_schema": {"type": "object",
                      "properties": {"candidate_name": {"type": "string"},
                                     "role_id": {"type": "string"}},
                      "required": ["candidate_name", "role_id"]}},
    {"name": "submit_answer",
     "description": "Record a candidate answer verbatim. The interviewer may ask at most one adaptive follow-up per question; otherwise returns the next question or done.",
     "input_schema": {"type": "object",
                      "properties": {"screen_id": {"type": "string"},
                                     "answer": {"type": "string"}},
                      "required": ["screen_id", "answer"]}},
    {"name": "score_screen",
     "description": "Score a finished screen 1-5 per rubric dimension with verbatim evidence, and return the summary (overall score, recommendation, strengths, risks, next-step questions).",
     "input_schema": {"type": "object",
                      "properties": {"screen_id": {"type": "string"}},
                      "required": ["screen_id"]}},
    {"name": "get_screen",
     "description": "Read a screen's state, recorded answers and current question.",
     "input_schema": {"type": "object",
                      "properties": {"screen_id": {"type": "string"}},
                      "required": ["screen_id"]}},
    {"name": "get_summary",
     "description": "Read a scored screen's summary.",
     "input_schema": {"type": "object",
                      "properties": {"screen_id": {"type": "string"}},
                      "required": ["screen_id"]}},
    {"name": "list_screens",
     "description": "List all screens run on this server.",
     "input_schema": {"type": "object", "properties": {}, "required": []}},
]

_DISPATCH = {
    "list_roles": lambda a: list_roles(),
    "get_role_detail": lambda a: get_role_detail(a["role_id"]),
    "start_screen": lambda a: start_screen(a["candidate_name"], a["role_id"]),
    "submit_answer": lambda a: submit_answer(a["screen_id"], a["answer"]),
    "score_screen": lambda a: score_screen(a["screen_id"]),
    "get_screen": lambda a: get_screen(a["screen_id"]),
    "get_summary": lambda a: get_summary(a["screen_id"]),
    "list_screens": lambda a: list_screens(),
}


def dispatch(tool_name, arguments):
    """Call a tool by name with an arguments dict. Returns a JSON-able dict."""
    fn = _DISPATCH.get(tool_name)
    if not fn:
        return {"error": f"unknown tool: {tool_name}",
                "known_tools": sorted(_DISPATCH)}
    try:
        return fn(arguments or {})
    except KeyError as exc:
        return {"error": f"missing required argument: {exc}"}
    except Exception as exc:  # tools never raise to the transport
        return {"error": f"{tool_name} failed: {exc}"}
